import re
import secrets
import sqlite3
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

import config
import db
import reservations
import users

app = Flask(__name__)
app.secret_key = config.secret_key

PER_PAGE = 10


def get_csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = get_csrf_token


@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get("csrf_token")
        sent_token = request.form.get("csrf_token", "")
        if not token or not sent_token or not secrets.compare_digest(token, sent_token):
            flash("Lomakkeen turvatunniste puuttuu tai on vanhentunut. Yritä uudelleen.", "error")
            return redirect(url_for("index"))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Kirjaudu sisään nähdäksesi tämän sivun.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def paginate(total, requested_page):
    pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    page = max(1, min(requested_page or 1, pages))
    return page, pages


def empty_reservation_form():
    return {"name": "", "amount": "", "time": "", "cat": "", "classes": {}}


def reservation_form_from_db(reservation, classes):
    return {
        "name": reservation["name"],
        "amount": reservation["amount"],
        "time": reservation["time"],
        "cat": reservation["cat"] or "",
        "classes": {entry["name"]: entry["value"] for entry in classes},
    }


def parse_reservation_form(all_classes):
    form = {
        "name": request.form.get("name", "").strip(),
        "amount": request.form.get("amount", "").strip(),
        "time": request.form.get("time", "").strip(),
        "cat": request.form.get("cat", "").strip(),
        "classes": {},
    }
    errors = []

    if not form["name"]:
        errors.append("Anna varaukselle nimi.")
    elif len(form["name"]) > 30:
        errors.append("Varauksen nimi saa olla enintään 30 merkkiä.")

    if not re.fullmatch(r"[0-9]{1,4}", form["amount"]):
        errors.append("Anna henkilömäärä kokonaislukuna väliltä 1–9999.")
    elif not 1 <= int(form["amount"]) <= 9999:
        errors.append("Henkilömäärän tulee olla väliltä 1–9999.")

    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", form["time"]):
        errors.append("Anna aika muodossa HH:MM (24 tunnin kello), esim. 14:30.")

    if len(form["cat"]) > 20:
        errors.append("Kissan nimi saa olla enintään 20 merkkiä.")

    for entry in request.form.getlist("classes"):
        entry = entry.strip()
        if not entry:
            continue
        class_name, separator, class_value = entry.partition(":")
        class_name = class_name.strip()
        class_value = class_value.strip()
        if (
            not separator
            or class_name not in all_classes
            or class_value not in all_classes[class_name]
        ):
            errors.append("Valitse kelvollinen luokka.")
            break
        form["classes"][class_name] = class_value

    return form, errors


@app.route("/")
@login_required
def index():
    all_classes = reservations.get_all_classes()

    class_filter = request.args.get("class", "").strip()
    class_name = None
    class_value = None
    if class_filter:
        class_name, separator, class_value = class_filter.partition(":")
        if (
            not separator
            or class_name not in all_classes
            or class_value not in all_classes[class_name]
        ):
            class_filter = ""
            class_name = None
            class_value = None

    total = reservations.count_reservations(class_name, class_value)
    page, pages = paginate(total, request.args.get("page", 1, type=int))
    all_reservations = reservations.get_reservations(page, PER_PAGE, class_name, class_value)

    return render_template(
        "index.html",
        reservations=all_reservations,
        all_classes=all_classes,
        class_filter=class_filter,
        page=page,
        pages=pages,
        total=total,
    )


@app.route("/user/<int:user_id>")
@login_required
def show_user(user_id):
    user = users.get_user(user_id)
    if not user:
        flash("Käyttäjää ei löytynyt.", "error")
        return redirect(url_for("index"))

    user_reservations = users.get_reservations(user_id)
    return render_template("show_user.html", user=user, reservations=user_reservations)


@app.route("/find_reservation")
@login_required
def find_reservation():
    query = request.args.get("query", "").strip()
    total = reservations.count_found_reservations(query)
    page, pages = paginate(total, request.args.get("page", 1, type=int))
    results = reservations.find_reservations(query, page, PER_PAGE)

    return render_template(
        "find_reservation.html",
        query=query,
        results=results,
        page=page,
        pages=pages,
        total=total,
    )


@app.route("/reservation/<int:reservation_id>")
@login_required
def show_reservation(reservation_id):
    reservation = reservations.get_reservation(reservation_id)
    if not reservation:
        flash("Varausta ei löytynyt.", "error")
        return redirect(url_for("index"))

    classes = reservations.get_classes(reservation_id)
    comments = reservations.get_comments(reservation_id)
    return render_template(
        "show_reservation.html",
        reservation=reservation,
        classes=classes,
        comments=comments,
    )


@app.route("/new_reservation")
@login_required
def new_reservation():
    classes = reservations.get_all_classes()
    return render_template(
        "new_reservation.html",
        classes=classes,
        form=empty_reservation_form(),
    )


@app.route("/create_reservation", methods=["POST"])
@login_required
def create_reservation():
    all_classes = reservations.get_all_classes()
    form, errors = parse_reservation_form(all_classes)
    if errors:
        return render_template(
            "new_reservation.html",
            classes=all_classes,
            form=form,
            errors=errors,
        )

    reservation_id = reservations.add_reservation(
        form["name"],
        int(form["amount"]),
        form["time"],
        form["cat"],
        session["user_id"],
        form["classes"],
    )
    flash("Varaus luotu.", "success")
    return redirect(url_for("show_reservation", reservation_id=reservation_id))


@app.route("/create_comment", methods=["POST"])
@login_required
def create_comment():
    reservation_id = request.form.get("reservation_id", type=int)
    reservation = reservations.get_reservation(reservation_id) if reservation_id else None
    if not reservation:
        flash("Varausta ei löytynyt.", "error")
        return redirect(url_for("index"))

    comment = request.form.get("comment", "").strip()
    errors = []
    if not comment:
        errors.append("Kirjoita kommentti.")
    if len(comment) > 100:
        errors.append("Kommentti saa olla enintään 100 merkkiä.")

    if errors:
        return render_template(
            "show_reservation.html",
            reservation=reservation,
            classes=reservations.get_classes(reservation_id),
            comments=reservations.get_comments(reservation_id),
            comment_text=comment,
            errors=errors,
        )

    reservations.add_comment(reservation_id, session["user_id"], comment)
    flash("Kommentti lisätty.", "success")
    return redirect(url_for("show_reservation", reservation_id=reservation_id))


@app.route("/edit_reservation/<int:reservation_id>")
@login_required
def edit_reservation(reservation_id):
    reservation = reservations.get_reservation(reservation_id)
    if not reservation:
        flash("Varausta ei löytynyt.", "error")
        return redirect(url_for("index"))
    if reservation["user_id"] != session["user_id"]:
        flash("Voit muokata vain omia varauksiasi.", "error")
        return redirect(url_for("show_reservation", reservation_id=reservation_id))

    all_classes = reservations.get_all_classes()
    classes = reservations.get_classes(reservation_id)
    form = reservation_form_from_db(reservation, classes)
    return render_template(
        "edit_reservation.html",
        reservation=reservation,
        all_classes=all_classes,
        form=form,
    )


@app.route("/update_reservation", methods=["POST"])
@login_required
def update_reservation():
    reservation_id = request.form.get("reservation_id", type=int)
    reservation = reservations.get_reservation(reservation_id) if reservation_id else None
    if not reservation:
        flash("Varausta ei löytynyt.", "error")
        return redirect(url_for("index"))
    if reservation["user_id"] != session["user_id"]:
        flash("Voit muokata vain omia varauksiasi.", "error")
        return redirect(url_for("show_reservation", reservation_id=reservation_id))

    all_classes = reservations.get_all_classes()
    form, errors = parse_reservation_form(all_classes)
    if errors:
        return render_template(
            "edit_reservation.html",
            reservation=reservation,
            all_classes=all_classes,
            form=form,
            errors=errors,
        )

    reservations.update_reservation(
        reservation_id,
        form["name"],
        int(form["amount"]),
        form["time"],
        form["cat"],
        form["classes"],
    )
    flash("Varaus päivitetty.", "success")
    return redirect(url_for("show_reservation", reservation_id=reservation_id))


@app.route("/remove_reservation/<int:reservation_id>", methods=["GET", "POST"])
@login_required
def remove_reservation(reservation_id):
    reservation = reservations.get_reservation(reservation_id)
    if not reservation:
        flash("Varausta ei löytynyt.", "error")
        return redirect(url_for("index"))
    if reservation["user_id"] != session["user_id"]:
        flash("Voit poistaa vain omia varauksiasi.", "error")
        return redirect(url_for("show_reservation", reservation_id=reservation_id))

    if request.method == "GET":
        return render_template("remove_reservation.html", reservation=reservation)

    if "remove" in request.form:
        reservations.remove_reservation(reservation_id)
        flash("Varaus poistettu.", "success")
        return redirect(url_for("index"))

    return redirect(url_for("show_reservation", reservation_id=reservation_id))


@app.route("/edit_comment/<int:comment_id>", methods=["GET", "POST"])
@login_required
def edit_comment(comment_id):
    comment = reservations.get_comment(comment_id)
    if not comment:
        flash("Kommenttia ei löytynyt.", "error")
        return redirect(url_for("index"))
    if comment["user_id"] != session["user_id"]:
        flash("Voit muokata vain omia kommenttejasi.", "error")
        return redirect(url_for("show_reservation", reservation_id=comment["reservation_id"]))

    if request.method == "GET":
        return render_template("edit_comment.html", comment=comment)

    comment_text = request.form.get("comment", "").strip()
    errors = []
    if not comment_text:
        errors.append("Kirjoita kommentti.")
    if len(comment_text) > 100:
        errors.append("Kommentti saa olla enintään 100 merkkiä.")

    if errors:
        return render_template(
            "edit_comment.html",
            comment=comment,
            comment_text=comment_text,
            errors=errors,
        )

    reservations.update_comment(comment_id, comment_text)
    flash("Kommentti päivitetty.", "success")
    return redirect(url_for("show_reservation", reservation_id=comment["reservation_id"]))


@app.route("/remove_comment/<int:comment_id>", methods=["GET", "POST"])
@login_required
def remove_comment(comment_id):
    comment = reservations.get_comment(comment_id)
    if not comment:
        flash("Kommenttia ei löytynyt.", "error")
        return redirect(url_for("index"))
    if comment["user_id"] != session["user_id"]:
        flash("Voit poistaa vain omia kommenttejasi.", "error")
        return redirect(url_for("show_reservation", reservation_id=comment["reservation_id"]))

    if request.method == "GET":
        return render_template("remove_comment.html", comment=comment)

    if "remove" in request.form:
        reservations.remove_comment(comment_id)
        flash("Kommentti poistettu.", "success")
        return redirect(url_for("show_reservation", reservation_id=comment["reservation_id"]))

    return redirect(url_for("show_reservation", reservation_id=comment["reservation_id"]))


@app.route("/register")
def register():
    return render_template("register.html")


@app.route("/create", methods=["POST"])
def create():
    username = request.form.get("username", "").strip()
    password1 = request.form.get("password1", "")
    password2 = request.form.get("password2", "")

    errors = []
    if not re.fullmatch(r"\w{3,30}", username):
        errors.append("Käyttäjätunnus: 3–30 merkkiä, kirjaimia, numeroita tai alaviivoja.")
    if len(password1) < 8:
        errors.append("Salasanan tulee olla vähintään 8 merkkiä.")
    if len(password1) > 100:
        errors.append("Salasana saa olla enintään 100 merkkiä.")
    if not password1.strip():
        errors.append("Salasana ei voi koostua pelkistä välilyönneistä.")
    if password1 != password2:
        errors.append("Salasanat eivät ole samat.")

    if errors:
        return render_template("register.html", username=username, errors=errors)

    try:
        users.create_user(username, password1)
    except sqlite3.IntegrityError:
        errors.append("Tunnus on jo varattu.")
        return render_template("register.html", username=username, errors=errors)

    flash("Tunnus luotu. Voit nyt kirjautua sisään.", "success")
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if "user_id" in session:
            return redirect(url_for("index"))
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    errors = []
    if not username or not password:
        errors.append("Anna tunnus ja salasana.")
    if errors:
        return render_template("login.html", username=username, errors=errors)

    user_id = users.check_login(username, password)
    if not user_id:
        errors.append("Väärä tunnus tai salasana.")
        return render_template("login.html", username=username, errors=errors)

    session.clear()
    session["user_id"] = user_id
    session["username"] = username
    get_csrf_token()
    flash("Kirjauduit sisään.", "success")
    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Kirjauduit ulos.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
