"""Baza SQLite aplikacji: schemat i połączenie."""
import os
import sqlite3

KATALOG = os.path.dirname(os.path.abspath(__file__))
SCIEZKA = os.path.join(KATALOG, "dane", "baza.sqlite")

SCHEMAT = """
CREATE TABLE IF NOT EXISTS notowania (
    symbol TEXT NOT NULL, data TEXT NOT NULL,
    otwarcie REAL, max REAL, min REAL, zamkniecie REAL NOT NULL, wolumen REAL,
    PRIMARY KEY (symbol, data));
CREATE TABLE IF NOT EXISTS dywidendy (
    symbol TEXT NOT NULL, data TEXT NOT NULL, kwota REAL, PRIMARY KEY (symbol, data));
CREATE TABLE IF NOT EXISTS wiadomosci (
    id INTEGER PRIMARY KEY, czas TEXT NOT NULL, tytul TEXT NOT NULL, lead TEXT,
    url TEXT NOT NULL UNIQUE, zrodlo TEXT NOT NULL, typ TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS zdarzenia (
    data TEXT NOT NULL, opis TEXT NOT NULL, typ TEXT NOT NULL, PRIMARY KEY (data, opis));
CREATE TABLE IF NOT EXISTS komentarze (
    data TEXT PRIMARY KEY, tekst TEXT NOT NULL, zmiana REAL, zmiana_wig20 REAL);
CREATE TABLE IF NOT EXISTS notatki (
    id INTEGER PRIMARY KEY, data TEXT NOT NULL, tekst TEXT NOT NULL,
    utworzono TEXT NOT NULL, zmieniono TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS notatki_data ON notatki(data);
CREATE TABLE IF NOT EXISTS ulubione (data TEXT PRIMARY KEY, dodano TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ulubione_wiadomosci (
    wiadomosc_id INTEGER PRIMARY KEY REFERENCES wiadomosci(id), dodano TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS wiadomosci_czas ON wiadomosci(czas);
CREATE INDEX IF NOT EXISTS wiadomosci_typ ON wiadomosci(typ, czas);
CREATE TABLE IF NOT EXISTS finanse (
    zbior TEXT NOT NULL, id TEXT NOT NULL, poz INTEGER NOT NULL, json TEXT NOT NULL,
    PRIMARY KEY (zbior, id));
CREATE TABLE IF NOT EXISTS odswiezenia (
    id INTEGER PRIMARY KEY, czas TEXT NOT NULL, status TEXT NOT NULL, opis TEXT);
"""


def polacz():
    os.makedirs(os.path.dirname(SCIEZKA), exist_ok=True)
    con = sqlite3.connect(SCIEZKA, timeout=30)
    con.row_factory = sqlite3.Row
    con.create_function("plower", 1, lambda s: s.lower() if isinstance(s, str) else s, deterministic=True)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMAT)
    return con
