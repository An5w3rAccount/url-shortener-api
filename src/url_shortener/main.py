from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from datetime import datetime
import sqlite3
from random import randint
from typing import List, Annotated

app = FastAPI()
db_path = "../../data/app.db"

class UrlRecord(BaseModel):
    id: int | None
    url: str
    short_code: str
    created_at: datetime

class RequestUrl(BaseModel):
    url: str

class ResponseUrl(BaseModel):
    url: str
    short_code: str
    created_at: datetime

def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: str) -> None:
    conn = get_connection(db_path=db_path)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS urls(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        url TEXT NOT NULL,
        short_code TEXT NOT NULL,
        created_at TEXT NULL
    )
    """)
    conn.commit()
    conn.close()

def push_url_record(url_record: UrlRecord, db_path: str) -> None:
    conn = get_connection(db_path=db_path)
    conn.execute("INSERT INTO urls (url, short_code, created_at) VALUES (?, ?, ?)", (url_record.url, url_record.short_code, url_record.created_at))
    conn.commit()
    conn.close()

def get_url_record(short_code: str, db_path: str) -> UrlRecord:
    conn = get_connection(db_path=db_path)
    cur = conn.cursor()
    cur.execute("SELECT * FROM urls WHERE short_code=?", (short_code,))
    result = cur.fetchone()
    conn.close()
    return UrlRecord(**result)

def get_all_urls_records(db_path: str) -> List[UrlRecord]:
    conn = get_connection(db_path=db_path)
    cur = sqlite3.cursor()
    cur.execute("SELECT * FROM urls")
    result = cur.fetchall()
    records = []
    for re in result:
        valid_record = UrlRecord(**re)
        records.append(valid_record)
    return records

def get_random_code(used_codes: list):
    nums = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    letters = "abcd"

    values_nums = randint(1, 3)
    values_letters = 6 - values_nums
    code = ""

    while True:
        for _ in range(values_nums):
            idx = randint(0, 8)
            code += str(nums[idx])

        for _ in range(values_letters):
            idx = randint(0, 3)
            code += letters[idx]

        if code in used_codes:
            code = ""
        else:
            return code

def drop_url_record(short_code: str, db_path: str) -> None:
    conn = get_connection(db_path=db_path)
    cur = conn.cursor()
    cur.execute("DELETE FROM urls WHERE short_code=?", (short_code,))
    conn.commit()
    conn.close()

def update_url_param_in_db(short_code: str, new_url: UrlRecord, db_path: str) -> None:
    conn = get_connection(db_path=db_path)
    cur = conn.cursor()
    cur.execute("UPDATE urls SET url=? WHERE short_code=?", (new_url, short_code))
    conn.commit()
    conn.close()

@app.post("/shorten", response_model=ResponseUrl, status_code=201)
def shorten_url(url: RequestUrl):
    url_record = UrlRecord(
        id=None,
        url=str(url.url),
        short_code=get_random_code([]),
        created_at=datetime.now()
    )
    push_url_record(url_record=url_record, db_path=db_path)
    return ResponseUrl(url=url_record.url,
                       short_code=url_record.short_code,
                       created_at=url_record.created_at)

@app.get("/{short_code}", response_model=ResponseUrl)
def get_shortened_url(short_code: str):
    url_short_record = get_url_record(short_code=short_code, db_path=db_path)

    return RedirectResponse(url=url_short_record.url, status_code=307)

@app.get("/shorten/{short_code}/stats")
def get_shortened_url_stats(short_code: str):
    url_short_record = get_url_record(short_code=short_code, db_path=db_path)

    return ResponseUrl(url=url_short_record.url,
                       short_code=url_short_record.short_code,
                       created_at=url_short_record.created_at)

@app.put("/shorten/{short_code}")
def update_shortened_url(short_code: str, new_url: RequestUrl):
    update_url_param_in_db(short_code=short_code,
                           new_url=new_url,
                           db_path=db_path)

@app.delete("/shorten/{short_code}")
def delete_shortened_url(short_code: str):
    drop_url_record(short_code=short_code, db_path=db_path)

@app.get("/health")
def get_health():
    return {"status": "healthy", "online": True}

init_db(db_path=db_path)