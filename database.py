import os

import psycopg
from psycopg import sql


# 5433 is door of database inside docker, see compose.yaml
# inside docker compose.yaml gives other address, on laptop second value is used
def open_database():
    # tests use their own database, so they never touch shops of app
    name = os.environ.get("DATABASE_NAME", "shop")
    host = os.environ.get("DATABASE_HOST", "127.0.0.1")
    port = os.environ.get("DATABASE_PORT", "5433")
    # online database needs password, and nobody on the way can read what we send
    password = os.environ.get("DATABASE_PASSWORD")
    if password:
        return psycopg.connect(host=host, port=port, user="shop", dbname=name, password=password, sslmode="require")
    return psycopg.connect(host=host, port=port, user="shop", dbname=name)


# makes empty database with other name. everything after this call uses it
def use_test_database(name):
    os.environ["DATABASE_NAME"] = "shop"
    with open_database() as database:
        # database can not be made inside of transaction
        database.autocommit = True
        exists = database.execute("select 1 from pg_database where datname = %s", (name,)).fetchone()
        if exists is None:
            database.execute(sql.SQL("create database {}").format(sql.Identifier(name)))
    os.environ["DATABASE_NAME"] = name
