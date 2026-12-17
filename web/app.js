const CODE_KEY = (n) => `sbersql.code.${n}`;
const RES_KEY = "sbersql.results";

let results = {};
try {
  results = JSON.parse(localStorage.getItem(RES_KEY) || "{}");
} catch (e) {
  results = {};
}

let SQL = null;
let sqlLoading = null;
let busy = false;

const els = {
  list: document.getElementById("list"),
  bar: document.querySelector(".bar > i"),
  count: document.getElementById("count"),
  status: document.getElementById("status"),
  run: document.getElementById("run"),
  reset: document.getElementById("reset"),
};

function setStatus(text, isError = false) {
  els.status.textContent = text;
  els.status.classList.toggle("err", isError);
}

function updateProgress() {
  const done = SQL_DATA.tasks.filter((t) => {
    const r = results[t.num];
    return r && r.ok;
  }).length;
  els.count.textContent = `${done} из ${SQL_DATA.tasks.length}`;
  els.bar.style.width = `${(done / SQL_DATA.tasks.length) * 100}%`;
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function boldify(text) {
  return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
}

function makeCard(t) {
  const card = document.createElement("section");
  card.className = "card";
  card.id = `task-${t.num}`;

  const saved = localStorage.getItem(CODE_KEY(t.num));
  const code = saved === null ? "" : saved;

  card.innerHTML = `
    <h2><span class="num">${t.num}</span>${t.title}</h2>
    <div class="cols">вернуть: ${t.cols.join(", ")}${t.ordered ? " · с сортировкой" : ""}</div>
    <p class="ask">${t.ask}</p>
    <details>
      <summary>Подсказка</summary>
      <p>${t.hint}</p>
    </details>
    <div class="field-label">Твой запрос</div>
    <textarea id="code-${t.num}" spellcheck="false" autocapitalize="off" autocorrect="off"
      placeholder="-- напиши запрос"></textarea>
    <button class="check-one" data-num="${t.num}">Проверить запрос ${t.num}</button>
    <div class="verdict" id="verdict-${t.num}"></div>
    <button class="reveal" data-num="${t.num}" aria-expanded="false">Показать решение и разбор</button>
    <div class="solution" id="sol-${t.num}" hidden></div>
  `;

  const ta = card.querySelector("textarea");
  ta.value = code;
  ta.addEventListener("input", () => {
    localStorage.setItem(CODE_KEY(t.num), ta.value);
    const v = card.querySelector(".verdict");
    v.classList.remove("show", "ok", "bad");
    const prev = card.querySelector(".preview");
    if (prev) prev.remove();
  });

  card.querySelector(".check-one").addEventListener("click", (e) => {
    checkOne(Number(e.target.dataset.num), e.target);
  });

  card.querySelector(".reveal").addEventListener("click", (e) => {
    toggleSolution(Number(e.target.dataset.num), e.target);
  });

  return card;
}

function solutionHtml(num) {
  const t = SQL_DATA.tasks.find((x) => x.num === num);
  if (!t) return "";
  const whyNot = t.why_not.map((x) => `<li>${boldify(x)}</li>`).join("");
  const mistakes = t.mistakes.map((x) => `<li>${boldify(x)}</li>`).join("");
  return `
    <h3>Эталонный запрос</h3>
    <pre><code>${escapeHtml(t.ref)}</code></pre>
    <h3>Почему именно так</h3>
    <p>${boldify(t.why)}</p>
    <h3>Почему не другой вариант</h3>
    <ul>${whyNot}</ul>
    <h3>Типичные ошибки</h3>
    <ul>${mistakes}</ul>
    <p class="check"><b>Что проверяет тест.</b> ${boldify(t.check)}</p>
  `;
}

function toggleSolution(num, button) {
  const block = document.getElementById(`sol-${num}`);
  if (!block) return;
  if (block.hidden) {
    block.innerHTML = solutionHtml(num);
    block.hidden = false;
    button.textContent = "Скрыть решение";
    button.setAttribute("aria-expanded", "true");
  } else {
    block.hidden = true;
    button.textContent = "Показать решение и разбор";
    button.setAttribute("aria-expanded", "false");
  }
}

function render() {
  els.list.innerHTML = "";
  SQL_DATA.tasks.forEach((t) => els.list.appendChild(makeCard(t)));
  Object.entries(results).forEach(([num, r]) => showVerdict(Number(num), r));
  updateProgress();
}

function showVerdict(num, r) {
  const v = document.getElementById(`verdict-${num}`);
  if (!v || !r) return;
  v.className = `verdict show ${r.ok ? "ok" : "bad"}`;
  if (r.ok) {
    v.innerHTML = `<b>Верно.</b> ${r.message}`;
  } else {
    v.innerHTML = `<b>Не сошлось.</b> ${escapeHtml(r.message)}`;
  }
}

function showPreview(num, res) {
  const card = document.getElementById(`task-${num}`);
  if (!card) return;
  const old = card.querySelector(".preview");
  if (old) old.remove();
  if (!res || !res.columns) return;

  const wrap = document.createElement("div");
  wrap.className = "preview";
  const head = res.columns.map((c) => `<th>${escapeHtml(c)}</th>`).join("");
  const body = res.values
    .slice(0, 5)
    .map((row) => `<tr>${row.map((v) => `<td>${escapeHtml(v === null ? "NULL" : v)}</td>`).join("")}</tr>`)
    .join("");
  const more = res.values.length > 5
    ? `<p class="check">Показаны первые 5 строк из ${res.values.length}.</p>`
    : "";
  wrap.innerHTML = `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>${more}`;
  const verdict = card.querySelector(".verdict");
  verdict.insertAdjacentElement("afterend", wrap);
}

async function initSql() {
  if (SQL) return;
  if (!sqlLoading) {
    setStatus("Загружаю SQLite — около 700 КБ, один раз…");
    sqlLoading = initSqlJs({ locateFile: (f) => `sqljs/${f}` }).then((mod) => {
      SQL = mod;
    });
  }
  try {
    await sqlLoading;
  } catch (e) {
    setStatus(`SQLite не загрузился: ${e.message}. Проверь интернет и обнови страницу.`, true);
    throw e;
  }
}

function freshDb() {
  const db = new SQL.Database();
  db.run(SQL_DATA.schema);
  db.run(SQL_DATA.data);
  return db;
}

function runQuery(sqlText) {
  if (!sqlText || !sqlText.trim() || sqlText.replace(/--[^\n]*/g, "").trim() === "") {
    return { error: "Запрос пустой: напиши SELECT." };
  }
  let db = null;
  try {
    db = freshDb();
    const res = db.exec(sqlText);
    if (!res.length) return { error: "Запрос вернул пустой результат." };
    if (res.length > 1) return { error: "Нужен один запрос, а выполнено несколько." };
    return { columns: res[0].columns, values: res[0].values };
  } catch (e) {
    let msg = e.message || String(e);
    msg = msg.replace(/^Error:\s*/, "");
    if (/syntax error/i.test(msg)) {
      msg = `Синтаксическая ошибка: ${msg}`;
    } else if (/no such table/i.test(msg)) {
      msg = `Нет такой таблицы: ${msg}`;
    } else if (/no such column/i.test(msg)) {
      msg = `Нет такой колонки: ${msg}`;
    }
    return { error: msg };
  } finally {
    if (db) db.close();
  }
}

function sameValue(a, b) {
  if (typeof a === "number" && typeof b === "number") return Math.abs(a - b) < 0.011;
  return a === b;
}

function rowKey(row) {
  return JSON.stringify(row.map((v) => [typeof v, v]));
}

function compareRows(res, expected, ordered, cols) {
  if (res.columns.length !== cols.length) {
    return {
      ok: false,
      message: `Должно быть ${cols.length} колонки: ${cols.join(", ")}. Получено ${res.columns.length}.`,
    };
  }
  if (res.values.length === 0) {
    return { ok: false, message: "Запрос вернул 0 строк, а должен вернуть данные." };
  }
  if (res.values.length !== expected.length) {
    const diff = Math.abs(res.values.length - expected.length);
    return {
      ok: false,
      message: `Строк ${res.values.length} вместо ${expected.length} — ${res.values.length > expected.length ? "лишние" : "не хватает"} ${diff}.`,
    };
  }

  if (ordered) {
    for (let i = 0; i < expected.length; i++) {
      const got = res.values[i];
      const want = expected[i];
      if (got.length !== want.length || !got.every((v, j) => sameValue(v, want[j]))) {
        const gotSet = res.values.map(rowKey).sort().join("|");
        const wantSet = expected.map(rowKey).sort().join("|");
        if (gotSet === wantSet) {
          return {
            ok: false,
            message: "Все строки те же, но порядок другой — проверь ORDER BY.",
          };
        }
        return {
          ok: false,
          message: `Строки не совпадают: первая разница в строке ${i + 1}.`,
        };
      }
    }
    return { ok: true, message: `Строк ${res.values.length}, порядок верный.` };
  }

  const got = res.values.map(rowKey).sort();
  const want = expected.map(rowKey).sort();
  if (got.length !== want.length || got.some((k, i) => k !== want[i])) {
    return { ok: false, message: "Набор строк не совпадает: значения отличаются." };
  }
  return { ok: true, message: `Строк ${res.values.length}, набор верный.` };
}

async function checkOne(num, button) {
  if (busy) return;
  busy = true;
  const label = button ? button.textContent : null;
  if (button) {
    button.disabled = true;
    button.textContent = "Проверяю…";
  }
  try {
    await initSql();
    const task = SQL_DATA.tasks.find((t) => t.num === num);
    const sqlText = document.getElementById(`code-${num}`).value;
    const res = runQuery(sqlText);

    let r;
    if (res.error) {
      r = { ok: false, message: res.error };
    } else {
      r = compareRows(res, SQL_DATA.expected[num], task.ordered, task.cols);
      showPreview(num, res);
    }

    results[num] = r;
    localStorage.setItem(RES_KEY, JSON.stringify(results));
    showVerdict(num, r);
    updateProgress();
    setStatus(
      r.ok ? `Задача ${num}: верно. ${r.message}` : `Задача ${num}: не сошлось — ${r.message}`
    );
  } catch (e) {
    // статус выставлен в initSql
  } finally {
    busy = false;
    if (button) {
      button.disabled = false;
      button.textContent = label;
    }
  }
}

async function runAll() {
  if (busy) return;
  busy = true;
  els.run.disabled = true;
  els.run.textContent = "Проверяю…";

  try {
    await initSql();
    let solved = 0;
    for (const t of SQL_DATA.tasks) {
      setStatus(`Проверяю задачу ${t.num} из ${SQL_DATA.tasks.length}…`);
      const sqlText = document.getElementById(`code-${t.num}`).value;
      const res = runQuery(sqlText);
      let r;
      if (res.error) {
        r = { ok: false, message: res.error };
      } else {
        r = compareRows(res, SQL_DATA.expected[t.num], t.ordered, t.cols);
        showPreview(t.num, res);
      }
      results[t.num] = r;
      saveResult(t.num, r);
      if (r.ok) solved += 1;
    }
    setStatus(
      solved === SQL_DATA.tasks.length
        ? "Все 12 задач решены. Второй круг: поменяй данные в data.sql и реши снова."
        : `Решено ${solved} из ${SQL_DATA.tasks.length}. Проверка показывает, где разошлось.`
    );
  } catch (e) {
    // статус выставлен в initSql
  } finally {
    busy = false;
    els.run.disabled = false;
    els.run.textContent = "Проверить всё";
  }
}

function saveResult(num, r) {
  results[num] = r;
  localStorage.setItem(RES_KEY, JSON.stringify(results));
  showVerdict(num, r);
  updateProgress();
}

function resetResults() {
  results = {};
  localStorage.removeItem(RES_KEY);
  document.querySelectorAll(".verdict").forEach((v) => v.classList.remove("show", "ok", "bad"));
  document.querySelectorAll(".preview").forEach((p) => p.remove());
  updateProgress();
  setStatus("Прогресс сброшен. Запросы в окнах остались.");
}

els.run.addEventListener("click", runAll);
els.reset.addEventListener("click", resetResults);

render();
