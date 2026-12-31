"""A small model of the sync protocol from the README: a journal of records with one counter, on SQLite.

Written for this repository to show the idea. It is not the code of the board.
"""
import json
import sqlite3

SCHEMA = """
create table boards(id text primary key, seq integer not null default 0, epoch integer not null default 0);
create table records(board text, id text, seq integer, deleted integer, data text, primary key(board, id));
create table ops(board text, op text, seq integer, primary key(board, op));
create index pull on records(board, seq);
"""


class StaleEpoch(Exception):
    """The board was cleared after this client read it."""


class Server:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript(SCHEMA)

    def create(self, board):
        self.db.execute("insert into boards(id) values(?)", (board,))

    def push(self, board, op, epoch, changes):
        """Commits one operation. changes: {record id: data, or None to delete}. Returns its number."""
        self.db.execute("begin immediate")  # the order of numbers is the order of commits
        try:
            done = self.db.execute("select seq from ops where board=? and op=?", (board, op)).fetchone()
            if done:  # the answer was lost and the client repeats: same number, no second effect
                self.db.execute("rollback")
                return done[0]
            seq, current = self.db.execute("select seq, epoch from boards where id=?", (board,)).fetchone()
            if epoch != current:
                raise StaleEpoch(current)
            seq += 1
            for record, data in changes.items():
                self.db.execute("insert into records values(?,?,?,?,?) on conflict(board, id) do update set seq=excluded.seq, deleted=excluded.deleted, data=excluded.data",
                                (board, record, seq, data is None, json.dumps(data)))
            self.db.execute("insert into ops values(?,?,?)", (board, op, seq))
            self.db.execute("update boards set seq=? where id=?", (seq, board))
            self.db.execute("commit")
            return seq
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("rollback")
            raise

    def pull(self, board, after, limit=100):
        """Everything after the cursor. A page never splits one operation, otherwise its second half would be lost."""
        epoch = self.db.execute("select epoch from boards where id=?", (board,)).fetchone()[0]
        last = self.db.execute("select max(seq) from (select seq from records where board=? and seq>? order by seq limit ?)", (board, after, limit)).fetchone()[0]
        if last is None:
            return epoch, after, {}
        rows = self.db.execute("select id, deleted, data from records where board=? and seq>? and seq<=? order by seq", (board, after, last))
        return epoch, last, {r: None if gone else json.loads(data) for r, gone, data in rows}

    def clear(self, board):
        """A new epoch: an old tab that was offline cannot bring the erased drawing back."""
        self.db.execute("begin immediate")
        self.db.execute("delete from records where board=?", (board,))
        self.db.execute("update boards set epoch=epoch+1 where id=?", (board,))
        self.db.execute("commit")
