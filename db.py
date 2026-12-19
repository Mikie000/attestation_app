"""Доступ к БД PostgreSQL (psycopg2, SQL-запросы без ORM)."""
import configparser
import os
import psycopg2

from classifier import make_number

BASE = os.path.dirname(os.path.abspath(__file__))

SQL_HAS_DECISION = "SELECT COUNT(*) FROM decision WHERE at_id = %s AND sp_id = %s"
SQL_EMPTY_SCORES = """
    SELECT COUNT(*)
    FROM specialist sp JOIN criterion c ON c.pos_id = sp.pos_id
    LEFT JOIN assessment a ON a.cr_id = c.cr_id AND a.at_id = %s AND a.sp_id = sp.sp_id
    WHERE sp.sp_id = %s AND a.as_score IS NULL"""
SQL_MAX_SEQ = """
    SELECT COALESCE(MAX(CAST(SUBSTRING(dc_id, 12, 5) AS INTEGER)), 0)
    FROM decision WHERE SUBSTRING(dc_id, 7, 4) = %s"""
SQL_INSERT_DECISION = """
    INSERT INTO decision (dc_id, at_id, sp_id, dc_type, dc_date, dc_qualification,
                          dc_valid_until, dc_program, dc_reason, dc_recommendation)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""


def connect():
    cfg = configparser.ConfigParser()
    cfg.read(os.path.join(BASE, 'config.ini'), encoding='utf-8')
    return psycopg2.connect(**dict(cfg['database']))


class Database:
    def __init__(self):
        self.conn = connect()

    def query(self, sql, params=()):
        with self.conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def execute(self, sql, params=()):
        with self.conn.cursor() as cur:
            cur.execute(sql, params)
        self.conn.commit()

    def attestations(self):
        return self.query("""
            SELECT a.at_id, a.at_date, a.at_type, a.at_status, c.com_chairman,
                   COUNT(s.sp_id)
            FROM attestation a JOIN commission c ON c.com_id = a.com_id
            LEFT JOIN att_sheet s ON s.at_id = a.at_id
            GROUP BY a.at_id, c.com_chairman ORDER BY a.at_date DESC""")

    def sheets(self, at_id):
        return self.query("""
            SELECT s.sp_id, sp.sp_fullname, p.pos_name, d.dep_name,
                   s.sh_admitted, s.sh_total, dc.dc_type
            FROM att_sheet s
            JOIN specialist sp ON sp.sp_id = s.sp_id
            JOIN position p ON p.pos_id = sp.pos_id
            JOIN department d ON d.dep_id = p.dep_id
            LEFT JOIN decision dc ON dc.at_id = s.at_id AND dc.sp_id = s.sp_id
            WHERE s.at_id = %s ORDER BY sp.sp_fullname""", (at_id,))

    def sheet_info(self, at_id, sp_id):
        return self.query("""
            SELECT sp.sp_fullname, p.pos_name, d.dep_name, p.pos_id, d.dep_id,
                   a.at_type, a.at_date, sp.sp_experience
            FROM specialist sp JOIN position p ON p.pos_id = sp.pos_id
            JOIN department d ON d.dep_id = p.dep_id
            JOIN attestation a ON a.at_id = %s
            WHERE sp.sp_id = %s""", (at_id, sp_id))[0]

    def criteria_scores(self, at_id, sp_id):
        return self.query("""
            SELECT c.cr_id, c.cr_name, c.cr_weight, a.as_score, a.as_note
            FROM specialist sp JOIN criterion c ON c.pos_id = sp.pos_id
            LEFT JOIN assessment a ON a.cr_id = c.cr_id AND a.at_id = %s AND a.sp_id = sp.sp_id
            WHERE sp.sp_id = %s ORDER BY c.cr_id""", (at_id, sp_id))

    def save_scores(self, at_id, sp_id, rows, total):
        with self.conn.cursor() as cur:
            for cr_id, score, note in rows:
                cur.execute("""
                    INSERT INTO assessment VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (at_id, sp_id, cr_id)
                    DO UPDATE SET as_score = EXCLUDED.as_score, as_note = EXCLUDED.as_note""",
                            (at_id, sp_id, cr_id, score, note))
            cur.execute("UPDATE att_sheet SET sh_total = %s WHERE at_id = %s AND sp_id = %s",
                        (total, at_id, sp_id))
        self.conn.commit()

    def next_seq(self, year):
        r = self.query(SQL_MAX_SEQ, (str(year),))
        return r[0][0] + 1

    def save_decision(self, at_id, sp_id, dc_type, dc_date, fields):
        """Проверка условий и запись решения в одной транзакции."""
        cur = self.conn.cursor()
        try:
            cur.execute(SQL_HAS_DECISION, (at_id, sp_id))
            if cur.fetchone()[0] > 0:
                raise ValueError('Решение по листу уже оформлено.')
            cur.execute(SQL_EMPTY_SCORES, (at_id, sp_id))
            if cur.fetchone()[0] > 0:
                raise ValueError('Не все критерии оценены.')
            cur.execute('LOCK TABLE decision IN EXCLUSIVE MODE')
            cur.execute(SQL_MAX_SEQ, (str(dc_date.year),))
            seq = cur.fetchone()[0] + 1
            info = self.sheet_info(at_id, sp_id)
            dc_id = make_number(info[4], info[3], info[5],
                                dc_date.year, dc_type, seq)
            cur.execute(SQL_INSERT_DECISION,
                        (dc_id, at_id, sp_id, dc_type, dc_date) + fields)
            self.conn.commit()
            return dc_id
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def registry(self):
        return self.query("""
            SELECT dc.dc_id, sp.sp_fullname, p.pos_name, dc.dc_type, dc.dc_date,
                   COALESCE(dc.dc_qualification, dc.dc_program, dc.dc_reason, '')
            FROM decision dc JOIN specialist sp ON sp.sp_id = dc.sp_id
            JOIN position p ON p.pos_id = sp.pos_id ORDER BY dc.dc_date DESC, dc.dc_id""")
