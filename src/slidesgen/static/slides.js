/* ==========================================================================
   运行期：自写 CSS/JS 里的 "JS" 这一半。
   浏览器只拿到一个 JSON 数组（每页一段 HTML），剩下的都在这里做：
     1) 数据 → DOM（并把每页开头的 h1 提成标题条）
     2) 中英文引号之间补空格
     3) 整页自适应缩放（两阶段二分）
     4) 翻页 / 键盘 / 页码记忆
   这一层就是原文件里替代 reveal.js 的那部分，约 10 KB。
   ========================================================================== */
(() => {
  "use strict";

  /* ---------- 0. 没有数据时的演示页（调样式用，等价于模板自身可打开） ---------- */
  const DEMO_SLIDES = [
    String.raw`<h1>演示幻灯片</h1>
<h2>内容元素</h2>
<p>这是 <code>slides.html.j2</code> 的<strong>演示内容</strong>（无输入时的 fallback）。</p>
<ul>
  <li>按 <b>Space / → / j / l</b> 翻页，<b>← / h / k</b> 后退，<b>Home / End</b> 首末页</li>
  <li><b>f</b> 全屏，<b>q</b> 关闭窗口</li>
  <li>页码存在 sessionStorage，刷新后回到原页，且不污染 URL</li>
</ul>
<h2>行内元素</h2>
<blockquote>引用：一份讲义最好的状态，是它只是一个 html 文件。</blockquote>
<p>正文 <a href="#">链接</a>；行内 <code>code</code> 与<strong>粗体</strong>。</p>`,
    String.raw`<h1>长内容 · 自动缩放</h1>
<h2>代码与公式</h2>
<pre><code class="language-python">def fit(height, content):
    return min(1, height / max(1, content))
</code></pre>
<p>行内公式 $x^2 + y^2 = z^2$，块级公式：</p>
<p>$$\int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2}$$</p>
<h2>内容多时整页缩小</h2>
<ul>
  <li>不滚动、不裁剪，只缩小</li>
  <li>窗口 resize / 图片加载 / 公式排版后都会重新适配</li>
  <li>缩放只缩不放，内容少时保持原始字号</li>
  <li>要点：Lorem ipsum dolor sit amet, consectetur adipiscing elit.</li>
  <li>要点：Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.</li>
  <li>要点：Ut enim ad minim veniam, quis nostrud exercitation ullamco.</li>
  <li>要点：Duis aute irure dolor in reprehenderit in voluptate velit esse.</li>
  <li>要点：Excepteur sint occaecat cupidatat non proident.</li>
  <li>要点：Deserunt mollit anim id est laborum, sed quia consequuntur.</li>
  <li>要点：Eos qui ratione voluptatem sequi nesciunt, neque porro quisquam.</li>
  <li>要点：Qui dolorem ipsum quia dolor sit amet, consectetur, adipisci velit.</li>
  <li>要点：Sed quia non numquam eius modi tempora incidunt ut labore.</li>
  <li>要点：Ut enim ad minima veniam, quis nostrum exercitationem ullam.</li>
  <li>要点：Suscipit laboriosam nisi ut aliquid ex ea commodi consequatur.</li>
  <li>要点：Vero eos et accusamus et iusto odio dignissimos ducimus.</li>
</ul>`,
  ];

  /* ---------- 1. 中英文引号之间补空格 ----------
     只改文本节点，跳过代码、公式、媒体；也不跨块级元素，
     否则 "…代码…" 之后的行首会莫名多一个空格。 */
  function spaceChineseQuotes(root) {
    const letter = /[\p{Script=Han}A-Za-z]/u;
    const opening = "“‘「『";
    const closing = "”’」』";
    let previous = "";

    function visit(node) {
      if (node.nodeType === Node.TEXT_NODE) {
        let text = "";
        for (const char of node.data) {
          if (
            (letter.test(previous) && opening.includes(char)) ||
            (closing.includes(previous) && previous && letter.test(char))
          ) {
            text += " ";
          }
          text += char;
          previous = char;
        }
        node.data = text;
        return;
      }
      if (node.nodeType !== Node.ELEMENT_NODE) return;
      if (node.matches("pre,code,script,style,textarea,svg,math,mjx-container,img,video,audio,iframe")) {
        previous = "";
        return;
      }
      const block = node.matches("p,div,section,h1,h2,h3,h4,h5,h6,li,ul,ol,blockquote,table,tr,th,td,br,hr");
      if (block) previous = "";
      node.childNodes.forEach(visit);
      if (block) previous = "";
    }
    visit(root);
  }

  /* ---------- 2. 每页 HTML → <section class="slide"> ----------
     开头的 <h1> 提到 .titlebar（不参与缩放，左右始终顶格），其余进 .inner。 */
  function makeSlide(html) {
    const section = document.createElement("section");
    section.className = "slide";

    const m = html.match(/^\s*<h1[^>]*>[\s\S]*?<\/h1\s*>/i);
    const title = m ? '<div class="titlebar">' + m[0].trim() + "</div>" : "";
    const body = m ? html.slice(m[0].length) : html;
    section.innerHTML = title + '<div class="inner">' + body + "</div>";

    spaceChineseQuotes(section);

    // 整页只有一张图：去掉多余边距，让图尽量占满（原文件第 21/31 页就是这种）
    const inner = section.querySelector(".inner");
    if (inner.children.length === 1 && inner.firstElementChild.tagName === "IMG") {
      inner.firstElementChild.classList.add("solo");
    }
    return section;
  }

  /* ---------- 3. 数据 → DOM ---------- */
  const pager = document.getElementById("pager");
  let slides = [];

  try {
    const data = JSON.parse(document.getElementById("slides-data").textContent);
    if (Array.isArray(data) && data.length) {
      slides = data.map(makeSlide);
      slides.forEach((s) => document.body.insertBefore(s, pager));
    }
  } catch (e) {
    /* 模板单独打开 / 数据为空：走 DEMO */
  }

  if (!slides.length) {
    DEMO_SLIDES.forEach((html) => document.body.insertBefore(makeSlide(html), pager));
    slides = Array.from(document.querySelectorAll(".slide"));
  }

  /* ---------- 4. 页码：按文档路径存 sessionStorage，刷新恢复，不动 URL ---------- */
  const pageStorageKey = `slides:page:${location.pathname}${location.search}`;

  function savedPage() {
    try {
      const page = Number(sessionStorage.getItem(pageStorageKey));
      if (Number.isSafeInteger(page) && page >= 0) return Math.min(page, slides.length - 1);
    } catch (e) {
      /* 存储不可用时仍能正常浏览 */
    }
    return 0;
  }
  function rememberPage() {
    try {
      sessionStorage.setItem(pageStorageKey, String(i));
    } catch (e) {
      /* 同上 */
    }
  }

  let i = savedPage();
  const cur = document.getElementById("cur");
  const total = document.getElementById("total");

  // 恢复的页面直接显示、不播入场动画
  slides[i].classList.add("active", "no-anim");
  cur.textContent = i + 1;
  total.textContent = slides.length;
  rememberPage();

  highlight(slides[i]);
  fitSlides();
  if (window.MathJax && MathJax.typesetPromise) MathJax.typesetPromise().then(fitSlides, fitSlides);

  /* ---------- 5. 翻页 ---------- */
  function highlight(section) {
    if (!window.hljs) return;
    section.querySelectorAll("pre code").forEach((el) => hljs.highlightElement(el));
  }

  function show(n) {
    const target = Math.max(0, Math.min(n, slides.length - 1));
    if (target === i) return; // 越界翻页：不动
    const dir = target > i ? 1 : -1; // 前进从右推入，后退从左推入

    const old = slides[i];
    slides.forEach((s) => s.classList.remove("leaving", "no-anim"));
    old.style.setProperty("--dir", dir);
    old.classList.remove("active");
    old.classList.add("leaving"); // 旧页留在下层，动画结束再隐藏
    old.addEventListener("animationend", () => old.classList.remove("leaving"), { once: true });

    i = target;
    slides[i].style.setProperty("--dir", dir);
    slides[i].classList.add("active");
    cur.textContent = i + 1;
    rememberPage();
    window.scrollTo(0, 0);

    highlight(slides[i]);
    fitSlides();
    if (window.MathJax && MathJax.typesetPromise) MathJax.typesetPromise().then(fitSlides, fitSlides);
  }

  /* ---------- 6. 整页自适应缩放 ----------
     标题保留独立字号；正文按扣除标题、padding 后的真实空间先缩图，再整体缩小。
     用 transform 而不是改 font-size：transform 不改变布局尺寸，
     不会触发 ResizeObserver 自激循环。 */
  function fitSlides() {
    slides.forEach((s) => {
      if (!s.classList.contains("active")) return; // 隐藏页没有可测量的尺寸

      const inner = s.querySelector(".inner");
      const title = s.querySelector(".titlebar");
      const css = getComputedStyle(s);
      const width = s.clientWidth - parseFloat(css.paddingLeft) - parseFloat(css.paddingRight);
      const bottom = s.clientHeight - parseFloat(css.paddingBottom);

      // 极窄/极矮窗口或长标题：标题最多占屏幕 30%，给正文留空间。
      if (title) {
        title.style.fontSize = "";
        const base = parseFloat(css.fontSize);
        let lo = 0;
        let hi = base;
        for (let n = 0; n < 16; n++) {
          const size = (lo + hi) / 2;
          title.style.fontSize = `${size}px`;
          if (title.offsetHeight <= s.clientHeight * 0.3 && title.scrollWidth <= title.clientWidth) lo = size;
          else hi = size;
        }
        title.style.fontSize = `${lo}px`;
      }

      inner.style.transform = "none";
      const height = Math.max(1, bottom - inner.offsetTop);
      const images = inner.querySelectorAll("img");

      const contentScale = () =>
        Math.min(
          1,
          // scrollWidth 是整数；正常的满宽正文不能因亚像素圆整被误判为溢出。
          Math.max(1, Math.ceil(width)) / Math.max(1, inner.scrollWidth),
          Math.max(1, height - 1) / Math.max(1, inner.scrollHeight, inner.offsetHeight)
        );

      if (images.length) {
        // 每次从当前窗口重新计算，放大窗口后图片也能恢复大小。
        let hi = height / images.length;
        // 最小预留高度也随字号增长，避免全屏下图片退化成固定像素的小图。
        let lo = Math.min(parseFloat(css.fontSize) * 4, hi);
        const setImageHeight = (value) => inner.style.setProperty("--image-height", `${value}px`);

        setImageHeight(hi);
        if (contentScale() < 1) {
          setImageHeight(lo);
          if (contentScale() === 1) {
            // 实际测量整个布局：计入文字、图片间距以及多图，保留能放下的最大图片。
            for (let n = 0; n < 16; n++) {
              const mid = (lo + hi) / 2;
              setImageHeight(mid);
              if (contentScale() === 1) lo = mid;
              else hi = mid;
            }
            setImageHeight(lo);
          }
        }
      }

      inner.style.transform = `scale(${contentScale()})`;
    });
  }

  // 合并异步排版事件；transform 不改变布局尺寸，不会触发观察器循环。
  let fitFrame;
  function scheduleFit() {
    cancelAnimationFrame(fitFrame);
    fitFrame = requestAnimationFrame(fitSlides);
  }

  slides.forEach((s) => {
    if (window.ResizeObserver) {
      const observer = new ResizeObserver(scheduleFit);
      observer.observe(s.querySelector(".inner"));
      const title = s.querySelector(".titlebar");
      if (title) observer.observe(title);
    }
    s.addEventListener("load", scheduleFit, true);
    s.addEventListener("error", scheduleFit, true);
  });
  window.addEventListener("resize", scheduleFit);
  window.addEventListener("load", scheduleFit);
  if (document.fonts) {
    document.fonts.ready.then(scheduleFit);
    document.fonts.addEventListener("loadingdone", scheduleFit);
  }

  /* ---------- 7. 键盘 ---------- */
  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    switch (e.key) {
      case " ":
      case "ArrowRight":
      case "ArrowDown":
      case "j":
      case "l":
      case "Enter":
      case "PageDown":
        e.preventDefault();
        show(i + 1);
        break;
      case "ArrowLeft":
      case "ArrowUp":
      case "h":
      case "k":
      case "Backspace":
      case "PageUp":
        e.preventDefault();
        show(i - 1);
        break;
      case "Home":
        e.preventDefault();
        show(0);
        break;
      case "End":
        e.preventDefault();
        show(slides.length - 1);
        break;
      case "f":
        if (!document.fullscreenElement) document.documentElement.requestFullscreen();
        else document.exitFullscreen();
        break;
      case "q":
        window.close();
        break;
    }
  });

  // 触屏：左右滑翻页
  let touchX = null;
  document.addEventListener("touchstart", (e) => (touchX = e.touches[0].clientX), { passive: true });
  document.addEventListener(
    "touchend",
    (e) => {
      if (touchX === null) return;
      const dx = e.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 40) show(i + (dx < 0 ? 1 : -1));
      touchX = null;
    },
    { passive: true }
  );
})();
