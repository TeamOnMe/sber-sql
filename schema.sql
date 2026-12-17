-- Схема учебной базы. Две таблицы, как в тестовом задании.
DROP TABLE IF EXISTS DOCS;
DROP TABLE IF EXISTS PLACE;

CREATE TABLE DOCS (
    id     INTEGER PRIMARY KEY,
    code   TEXT NOT NULL,      -- штрих-код документа
    status TEXT NOT NULL,      -- статус записи
    date   TEXT NOT NULL,      -- дата операции, ГГГГ-ММ-ДД
    term   INTEGER NOT NULL,   -- срок хранения, лет
    vsp    TEXT NOT NULL       -- код подразделения
);

CREATE TABLE PLACE (
    vsp  TEXT PRIMARY KEY,     -- код подразделения
    city TEXT NOT NULL         -- город
);
