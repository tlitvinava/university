/* Фикстуры для браузерного теста extractor.js. Подключается после extractor.js. */
(function () {
  "use strict";

  const click = (sel, idx) => (root) => {
    const list = root.querySelectorAll(sel);
    return list[idx || 0] || null;
  };

  window.__FIXTURES = [
    {
      name: "input + label[for] (клик по вопросу)",
      html: `
        <div class="card">
          <p class="q">Столица Франции?</p>
          <div class="opts">
            <div><input type="radio" name="q1" id="o1"><label for="o1">Париж</label></div>
            <div><input type="radio" name="q1" id="o2"><label for="o2">Лондон</label></div>
            <div><input type="radio" name="q1" id="o3"><label for="o3">Берлин</label></div>
          </div>
        </div>`,
      click: click(".q"),
      expect: { question: "Столица Франции?", options: ["Париж", "Лондон", "Берлин"], inOption: false }
    },
    {
      name: "input + label[for] (клик по label)",
      html: `
        <div class="card">
          <p class="q">Столица Японии?</p>
          <div class="opts">
            <div><input type="radio" name="q2" id="j1"><label for="j1">Токио</label></div>
            <div><input type="radio" name="q2" id="j2"><label for="j2">Киото</label></div>
            <div><input type="radio" name="q2" id="j3"><label for="j3">Осака</label></div>
          </div>
        </div>`,
      click: click("label[for=j2]"),
      expect: { question: "Столица Японии?", options: ["Токио", "Киото", "Осака"], inOption: true }
    },
    {
      name: "label-обёртка с вложенным span",
      html: `
        <div class="card">
          <h3>Выберите верный ответ</h3>
          <p class="q">2 + 2 = ?</p>
          <label class="opt" style="display:block;cursor:pointer"><input type="radio" name="q3"><span>Три</span></label>
          <label class="opt" style="display:block;cursor:pointer"><input type="radio" name="q3"><span><b>Четыре</b></span></label>
          <label class="opt" style="display:block;cursor:pointer"><input type="radio" name="q3"><span>Пять</span></label>
        </div>`,
      click: (root) => root.querySelectorAll(".opt span b")[0],
      expect: { question: "2 + 2 = ?", options: ["Три", "Четыре", "Пять"], inOption: true }
    },
    {
      name: "ul > li, клик по вложенному span",
      html: `
        <div class="card">
          <p class="q">Какой цвет у неба?</p>
          <ul class="answers">
            <li style="cursor:pointer"><span>Синий</span></li>
            <li style="cursor:pointer"><span>Зелёный</span></li>
            <li style="cursor:pointer"><span>Красный</span></li>
          </ul>
        </div>`,
      click: (root) => root.querySelectorAll("li span")[1],
      expect: { question: "Какой цвет у неба?", options: ["Синий", "Зелёный", "Красный"], inOption: true }
    },
    {
      name: "pm-test: div.option (клик по вопросу)",
      html: `
        <section class="card" id="quizScreen">
          <div class="meta"><span>Вопрос 1 из 10</span><span>Отвечено: 0</span></div>
          <div class="progress"><div style="width:10%"></div></div>
          <div class="q-number">ВОПРОС 1</div>
          <div class="question" id="questionText">Что НЕ является характеристикой проекта?</div>
          <div class="options" id="options">
            <div class="option" data-index="0" style="cursor:pointer"><div class="mark">A</div><div>Уникальность результата</div></div>
            <div class="option" data-index="1" style="cursor:pointer"><div class="mark">B</div><div>Временный характер (есть начало и окончание)</div></div>
            <div class="option" data-index="2" style="cursor:pointer"><div class="mark">C</div><div>Повторяющаяся деятельность каждый месяц</div></div>
            <div class="option" data-index="3" style="cursor:pointer"><div class="mark">D</div><div>Постепенное уточнение содержания по мере выполнения</div></div>
          </div>
          <div class="controls"><button>← Назад</button><button>Дальше →</button></div>
          <div class="hint">Можно выбирать 1–4 с клавишами, Enter — следующий вопрос. Ответы можно менять.</div>
        </section>`,
      click: click(".question"),
      expect: {
        question: "Что НЕ является характеристикой проекта?",
        options: [
          "Уникальность результата",
          "Временный характер (есть начало и окончание)",
          "Повторяющаяся деятельность каждый месяц",
          "Постепенное уточнение содержания по мере выполнения"
        ],
        inOption: false
      }
    },
    {
      name: "pm-test: div.option (клик по вложенному тексту варианта)",
      html: `
        <section class="card">
          <div class="meta"><span>Вопрос 2 из 10</span><span>Отвечено: 0</span></div>
          <div class="q-number">ВОПРОС 2</div>
          <div class="question">Проект длится 2,5 года. Какое утверждение проигнорировано?</div>
          <div class="options">
            <div class="option" data-index="0" style="cursor:pointer"><div class="mark">A</div><div>Проект является временным мероприятием</div></div>
            <div class="option" data-index="1" style="cursor:pointer"><div class="mark">B</div><div>Проект всегда имеет уникальный продукт</div></div>
            <div class="option" data-index="2" style="cursor:pointer"><div class="mark">C</div><div>Все изменения должны фиксироваться в контракте</div></div>
          </div>
          <div class="controls"><button>← Назад</button><button>Дальше →</button></div>
        </section>`,
      click: (root) => root.querySelectorAll(".option")[1].lastElementChild,
      expect: {
        question: "Проект длится 2,5 года. Какое утверждение проигнорировано?",
        options: ["Проект является временным мероприятием", "Проект всегда имеет уникальный продукт", "Все изменения должны фиксироваться в контракте"],
        inOption: true
      }
    },
    {
      name: "ARIA radiogroup с aria-label",
      html: `
        <div class="card">
          <h2>Выберите один вариант</h2>
          <p class="q">Какой метод является итеративным?</p>
          <div role="radiogroup" aria-label="Варианты ответа">
            <div role="radio" aria-checked="false" aria-label="Scrum" style="display:block;width:120px;height:24px"></div>
            <div role="radio" aria-checked="false" aria-label="Waterfall" style="display:block;width:120px;height:24px"></div>
            <div role="radio" aria-checked="false" aria-label="V-модель" style="display:block;width:120px;height:24px"></div>
          </div>
        </div>`,
      click: click(".q"),
      expect: { question: "Какой метод является итеративным?", options: ["Scrum", "Waterfall", "V-модель"], inOption: false }
    },
    {
      name: "ARIA radio с текстом внутри",
      html: `
        <div class="card">
          <p class="q">Что такое спринт?</p>
          <div role="radiogroup">
            <div role="radio" tabindex="0" style="cursor:pointer"><span>Короткий цикл работы</span></div>
            <div role="radio" tabindex="0" style="cursor:pointer"><span>Весь проект целиком</span></div>
            <div role="radio" tabindex="0" style="cursor:pointer"><span>Отчёт для заказчика</span></div>
          </div>
        </div>`,
      click: (root) => root.querySelectorAll('[role=radio] span')[2],
      expect: { question: "Что такое спринт?", options: ["Короткий цикл работы", "Весь проект целиком", "Отчёт для заказчика"], inOption: true }
    },
    {
      name: "AntD/MUI-подобная вложенность со скрытым input",
      html: `
        <div class="question-card">
          <div class="title">Какой компонент выбран?</div>
          <div role="radiogroup" class="MuiFormGroup-root">
            <label class="MuiFormControlLabel-root" style="display:flex;cursor:pointer">
              <span class="MuiRadio-root"><input type="radio" name="mui" value="a" style="opacity:0;position:absolute;width:1px;height:1px"></span>
              <span class="MuiTypography-root">Вариант A</span>
            </label>
            <label class="MuiFormControlLabel-root" style="display:flex;cursor:pointer">
              <span class="MuiRadio-root"><input type="radio" name="mui" value="b" style="opacity:0;position:absolute;width:1px;height:1px"></span>
              <span class="MuiTypography-root">Вариант B</span>
            </label>
            <label class="MuiFormControlLabel-root" style="display:flex;cursor:pointer">
              <span class="MuiRadio-root"><input type="radio" name="mui" value="c" style="opacity:0;position:absolute;width:1px;height:1px"></span>
              <span class="MuiTypography-root">Вариант C</span>
            </label>
          </div>
        </div>`,
      click: click(".title"),
      expect: { question: "Какой компонент выбран?", options: ["Вариант A", "Вариант B", "Вариант C"], inOption: false }
    },
    {
      name: "select с disabled-плейсхолдером",
      html: `
        <div class="card">
          <p class="q">Сколько сторон у треугольника?</p>
          <select id="answer">
            <option value="" disabled selected>Выберите вариант</option>
            <option value="1">Одна</option>
            <option value="2">Две</option>
            <option value="3">Три</option>
            <option value="4">Четыре</option>
          </select>
        </div>`,
      click: click(".q"),
      expect: { question: "Сколько сторон у треугольника?", options: ["Одна", "Две", "Три", "Четыре"], inOption: false }
    },
    {
      name: "таблица с вариантами",
      html: `
        <div class="card">
          <p class="q">Какая единица измеряет силу тока?</p>
          <table>
            <tbody>
              <tr style="cursor:pointer"><td>A</td><td>Вольт</td></tr>
              <tr style="cursor:pointer"><td>B</td><td>Ампер</td></tr>
              <tr style="cursor:pointer"><td>C</td><td>Ом</td></tr>
            </tbody>
          </table>
        </div>`,
      click: (root) => root.querySelectorAll("tr")[1].children[1],
      expect: { question: "Какая единица измеряет силу тока?", options: ["Вольт", "Ампер", "Ом"], inOption: true }
    },
    {
      name: "кнопки-варианты с Next/Prev в той же группе",
      html: `
        <div class="question-wrap">
          <h3>Вопрос 3</h3>
          <p class="q">Кто управляет проектом?</p>
          <div class="answers">
            <button type="button">Руководитель проекта</button>
            <button type="button">Спонсор</button>
            <button type="button">Заказчик</button>
            <button type="button">Функциональный руководитель</button>
            <button type="button" class="nav">← Назад</button>
            <button type="button" class="nav">Дальше →</button>
            <button type="button" class="nav">Завершить тест ✓</button>
          </div>
        </div>`,
      click: click(".q"),
      expect: {
        question: "Кто управляет проектом?",
        options: ["Руководитель проекта", "Спонсор", "Заказчик", "Функциональный руководитель"],
        inOption: false
      }
    },
    {
      name: "несколько вопросов: клик по второму",
      html: `
        <div class="quiz">
          <div class="q-block">
            <p class="q">Вопрос 1: Что такое проект?</p>
            <div class="options">
              <div class="option" style="cursor:pointer"><span class="mark">A</span> Временное усилие</div>
              <div class="option" style="cursor:pointer"><span class="mark">B</span> Постоянный процесс</div>
            </div>
          </div>
          <div class="q-block">
            <p class="q">Вопрос 2: Что такое программа?</p>
            <div class="options">
              <div class="option" style="cursor:pointer"><span class="mark">A</span> Набор связанных проектов</div>
              <div class="option" style="cursor:pointer"><span class="mark">B</span> Один спринт</div>
              <div class="option" style="cursor:pointer"><span class="mark">C</span> Штатное расписание</div>
            </div>
          </div>
          <div class="q-block">
            <p class="q">Вопрос 3: Что такое портфель?</p>
            <div class="options">
              <div class="option" style="cursor:pointer"><span class="mark">A</span> Набор программ и проектов</div>
              <div class="option" style="cursor:pointer"><span class="mark">B</span> Один контракт</div>
            </div>
          </div>
          <template><div class="q-block"><p class="q">Скрытый шаблон?</p><div class="options"><div class="option">A</div><div class="option">B</div></div></div></template>
          <div class="q-block" style="display:none"><p class="q">Скрытый вопрос?</p><div class="options"><div class="option">A</div><div class="option">B</div></div></div>
        </div>`,
      click: click(".q-block:nth-of-type(2) .q"),
      expect: {
        question: "Что такое программа?",
        options: ["Набор связанных проектов", "Один спринт", "Штатное расписание"],
        inOption: false
      }
    },
    {
      name: "скрытые дубли: мобильная копия display:none",
      html: `
        <div class="wrap">
          <div class="question-card" style="display:none">
            <p class="q">Скрытый вопрос?</p>
            <div class="options">
              <div class="option" style="cursor:pointer">Скрытый A</div>
              <div class="option" style="cursor:pointer">Скрытый B</div>
            </div>
          </div>
          <div class="question-card">
            <p class="q">Видимый вопрос?</p>
            <div class="options">
              <div class="option" style="cursor:pointer">Видимый A</div>
              <div class="option" style="cursor:pointer">Видимый B</div>
              <div class="option" style="cursor:pointer">Видимый C</div>
            </div>
          </div>
        </div>`,
      click: click(".question-card:not([style]) .q"),
      expect: { question: "Видимый вопрос?", options: ["Видимый A", "Видимый B", "Видимый C"], inOption: false }
    },
    {
      name: "KaTeX и MathJax без дублей",
      html: `
        <div class="card">
          <div class="q">Найдите значение
            <span class="katex"><span class="katex-mathml"><math><semantics><mrow><mi>x</mi></mrow><annotation>x</annotation></semantics></math></span><span class="katex-html" aria-hidden="true">x+1</span></span>
            при x = 2
            <span class="MathJax"><span class="MathJax_MathML">ДУБЛЬ</span><span class="MathJax_CHTML">(2x)</span></span>
          </div>
          <div class="answers">
            <div class="answer" style="cursor:pointer"><span class="katex"><span class="katex-mathml"><math><mn>3</mn><annotation>3</annotation></math></span><span class="katex-html" aria-hidden="true">3</span></span></div>
            <div class="answer" style="cursor:pointer"><span class="katex"><span class="katex-mathml"><math><mn>4</mn><annotation>4</annotation></math></span><span class="katex-html" aria-hidden="true">4</span></span></div>
            <div class="answer" style="cursor:pointer"><span class="katex"><span class="katex-mathml"><math><mn>5</mn><annotation>5</annotation></math></span><span class="katex-html" aria-hidden="true">5</span></span></div>
          </div>
        </div>`,
      click: click(".q"),
      expect: { question: "Найдите значение x+1 при x = 2 (2x)", options: ["3", "4", "5"], inOption: false }
    },
    {
      name: "вложенная разметка, img alt, code",
      html: `
        <div class="card">
          <p class="q">Выбери <strong>правильный</strong> ответ<br>из списка</p>
          <div class="choices">
            <div class="choice" style="cursor:pointer"><span class="badge">A)</span> <img alt="график роста" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="> <code>O(n)</code> <b>вариант</b></div>
            <div class="choice" style="cursor:pointer"><span class="badge">B)</span> <img alt="схема сети" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="></div>
            <div class="choice" style="cursor:pointer"><span class="badge">C)</span> <code>O(log n)</code> и <i>поиск</i></div>
          </div>
        </div>`,
      click: click(".q"),
      expect: {
        question: "Выбери правильный ответ из списка",
        options: ["график роста O(n) вариант", "схема сети", "O(log n) и поиск"],
        inOption: false
      }
    },
    {
      name: "open Shadow DOM: клик по вопросу",
      html: `<div id="shadowHost"></div>`,
      setup: (root) => {
        const host = root.querySelector("#shadowHost");
        const sr = host.attachShadow({ mode: "open" });
        sr.innerHTML = `
          <div class="card">
            <p class="q">Вопрос из Shadow DOM?</p>
            <div class="options">
              <div class="option" style="cursor:pointer"><span class="mark">A</span> Первый</div>
              <div class="option" style="cursor:pointer"><span class="mark">B</span> Второй</div>
              <div class="option" style="cursor:pointer"><span class="mark">C</span> Третий</div>
            </div>
          </div>`;
      },
      click: (root) => root.querySelector("#shadowHost").shadowRoot.querySelector(".q"),
      expect: { question: "Вопрос из Shadow DOM?", options: ["Первый", "Второй", "Третий"], inOption: false }
    },
    {
      name: "open Shadow DOM: клик по варианту",
      html: `<div id="shadowHost2"></div>`,
      setup: (root) => {
        const host = root.querySelector("#shadowHost2");
        const sr = host.attachShadow({ mode: "open" });
        sr.innerHTML = `
          <div class="card">
            <p class="q">Какой вариант в тени?</p>
            <div class="options">
              <div class="option" style="cursor:pointer"><span class="mark">A</span> Альфа</div>
              <div class="option" style="cursor:pointer"><span class="mark">B</span> Бета</div>
            </div>
          </div>`;
      },
      click: (root) => root.querySelector("#shadowHost2").shadowRoot.querySelectorAll(".option")[1],
      expect: { question: "Какой вариант в тени?", options: ["Альфа", "Бета"], inOption: true }
    },
    {
      name: "негатив: nav-меню не считается вариантами",
      html: `
        <header>
          <nav>
            <ul>
              <li><a href="#">Главная</a></li>
              <li><a href="#">О нас</a></li>
              <li><a href="#">Контакты</a></li>
            </ul>
          </nav>
        </header>
        <main><article><h1>Статья</h1><p>Обычный текст статьи без теста.</p></article></main>`,
      click: click("nav li"),
      expect: { options: [], raw: true }
    },
    {
      name: "негатив: статья без вариантов -> raw",
      html: `
        <article class="post">
          <h1>Заголовок статьи</h1>
          <p class="text">Это обычная статья без вопроса и без вариантов ответа. Здесь просто несколько предложений текста.</p>
        </article>`,
      click: click(".text"),
      expect: { question: "Это обычная статья без вопроса и без вариантов ответа. Здесь просто несколько предложений текста.", options: [], raw: true }
    },
    {
      name: "негатив: маркированный список в статье — не варианты",
      html: `
        <article>
          <h1>Полезные свойства</h1>
          <p class="text">У этого подхода есть несколько особенностей.</p>
          <ul>
            <li>Первая особенность</li>
            <li>Вторая особенность</li>
            <li>Третья особенность</li>
          </ul>
        </article>`,
      click: click(".text"),
      expect: { options: [], raw: true }
    },
    {
      name: "nbsp, нумерация вопроса и вариантов",
      html: `
        <div class="card">
          <p class="q">Вопрос 5.&nbsp;Что&nbsp;такое&nbsp;проект?</p>
          <div class="options">
            <div class="option" style="cursor:pointer">1) Временное&nbsp;усилие</div>
            <div class="option" style="cursor:pointer">2) Постоянный&nbsp;процесс</div>
            <div class="option" style="cursor:pointer">а) Штатная&nbsp;единица</div>
          </div>
        </div>`,
      click: click(".q"),
      expect: { question: "Что такое проект?", options: ["Временное усилие", "Постоянный процесс", "Штатная единица"], inOption: false }
    },
    {
      name: "длинный вопрос и 15 длинных вариантов",
      html: `<div class="card"><p class="q"></p><div class="options"></div></div>`,
      setup: (root) => {
        const q = root.querySelector(".q");
        q.textContent = "Вопрос: " + "б".repeat(2200) + "?";
        const box = root.querySelector(".options");
        for (let i = 1; i <= 15; i++) {
          const d = document.createElement("div");
          d.className = "option";
          d.style.cursor = "pointer";
          d.textContent = "Вариант " + i + " " + "а".repeat(460);
          box.appendChild(d);
        }
      },
      click: click(".q"),
      expect: { questionLength: 2000, optionCount: 12, optionMaxLength: 400, inOption: false }
    }
  ];
})();
