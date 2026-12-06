import db


def get_all_classes():
    sql = "SELECT name, value FROM classes ORDER BY id"
    result = db.query(sql)
    classes = {}
    for row in result:
        classes.setdefault(row["name"], []).append(row["value"])

    return classes


def add_reservation(name, amount, time, cat, user_id, classes):
    sql = """INSERT INTO reservations (name, amount, time, cat, user_id)
            VALUES (?, ?, ?, ?, ?)"""
    db.execute(sql, [name, amount, time, cat, user_id])

    reservation_id = db.last_insert_id()
    sql = "INSERT INTO reservation_classes (reservation_id, name, value) VALUES (?, ?, ?)"
    for class_name, class_value in classes.items():
        db.execute(sql, [reservation_id, class_name, class_value])

    return reservation_id


def add_comment(reservation_id, user_id, comment):
    sql = """INSERT INTO comments (reservation_id, user_id, comment)
            VALUES (?, ?, ?)"""
    db.execute(sql, [reservation_id, user_id, comment])


def update_comment(comment_id, comment):
    sql = "UPDATE comments SET comment = ? WHERE id = ?"
    db.execute(sql, [comment, comment_id])


def remove_comment(comment_id):
    sql = "DELETE FROM comments WHERE id = ?"
    db.execute(sql, [comment_id])


def get_comments(reservation_id):
    sql = """SELECT comments.id,
                    comments.comment,
                    comments.user_id,
                    users.username
                FROM comments, users
                WHERE comments.reservation_id = ? AND comments.user_id = users.id
                ORDER BY comments.id DESC"""
    return db.query(sql, [reservation_id])


def get_comment(comment_id):
    sql = """SELECT comments.id,
                    comments.reservation_id,
                    comments.comment,
                    comments.user_id,
                    users.username
                FROM comments, users
                WHERE comments.id = ? AND comments.user_id = users.id"""
    result = db.query(sql, [comment_id])
    return result[0] if result else None


def get_classes(reservation_id):
    sql = "SELECT name, value FROM reservation_classes WHERE reservation_id = ?"
    return db.query(sql, [reservation_id])


def get_reservations(page, per_page, class_name=None, class_value=None):
    sql = "SELECT DISTINCT reservations.id, reservations.name FROM reservations"
    params = []
    if class_name is not None:
        sql += """ JOIN reservation_classes
                    ON reservation_classes.reservation_id = reservations.id
                   WHERE reservation_classes.name = ?
                     AND reservation_classes.value = ?"""
        params.extend([class_name, class_value])
    sql += " ORDER BY reservations.id DESC LIMIT ? OFFSET ?"
    params.extend([per_page, (page - 1) * per_page])
    return db.query(sql, params)


def count_reservations(class_name=None, class_value=None):
    sql = "SELECT COUNT(DISTINCT reservations.id) FROM reservations"
    params = []
    if class_name is not None:
        sql += """ JOIN reservation_classes
                    ON reservation_classes.reservation_id = reservations.id
                   WHERE reservation_classes.name = ?
                     AND reservation_classes.value = ?"""
        params.extend([class_name, class_value])
    return db.query(sql, params)[0][0]


def get_reservation(reservation_id):
    sql = """SELECT reservations.id,
                    reservations.name,
                    reservations.amount,
                    reservations.time,
                    users.id user_id,
                    reservations.cat,
                    users.username
             FROM reservations, users
             WHERE reservations.user_id = users.id AND
                   reservations.id = ?"""
    result = db.query(sql, [reservation_id])
    return result[0] if result else None


def update_reservation(reservation_id, name, amount, time, cat, classes):
    sql = """UPDATE reservations SET name = ?,
                                     amount = ?,
                                     time = ?,
                                     cat = ?
                                WHERE id = ?"""
    db.execute(sql, [name, amount, time, cat, reservation_id])

    sql = "DELETE FROM reservation_classes WHERE reservation_id = ?"
    db.execute(sql, [reservation_id])

    sql = "INSERT INTO reservation_classes (reservation_id, name, value) VALUES (?, ?, ?)"
    for class_name, class_value in classes.items():
        db.execute(sql, [reservation_id, class_name, class_value])


def remove_reservation(reservation_id):
    sql = "DELETE FROM comments WHERE reservation_id = ?"
    db.execute(sql, [reservation_id])
    sql = "DELETE FROM reservation_classes WHERE reservation_id = ?"
    db.execute(sql, [reservation_id])
    sql = "DELETE FROM reservations WHERE id = ?"
    db.execute(sql, [reservation_id])


def find_reservations(query, page, per_page):
    sql = "SELECT DISTINCT reservations.id, reservations.name FROM reservations"
    params = []
    if query:
        like = "%" + query + "%"
        sql += """ WHERE reservations.name LIKE ?
                     OR reservations.cat LIKE ?
                     OR EXISTS (
                            SELECT 1
                              FROM reservation_classes
                             WHERE reservation_classes.reservation_id = reservations.id
                               AND (reservation_classes.name LIKE ?
                                    OR reservation_classes.value LIKE ?)
                        )"""
        params.extend([like, like, like, like])
    sql += " ORDER BY reservations.id DESC LIMIT ? OFFSET ?"
    params.extend([per_page, (page - 1) * per_page])
    return db.query(sql, params)


def count_found_reservations(query):
    sql = "SELECT COUNT(DISTINCT reservations.id) FROM reservations"
    params = []
    if query:
        like = "%" + query + "%"
        sql += """ WHERE reservations.name LIKE ?
                     OR reservations.cat LIKE ?
                     OR EXISTS (
                            SELECT 1
                              FROM reservation_classes
                             WHERE reservation_classes.reservation_id = reservations.id
                               AND (reservation_classes.name LIKE ?
                                    OR reservation_classes.value LIKE ?)
                        )"""
        params.extend([like, like, like, like])
    return db.query(sql, params)[0][0]
