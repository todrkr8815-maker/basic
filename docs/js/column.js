// 칼럼 목록과 글 보기 (주소 뒤 #글id 로 글을 엽니다)
(function () {
  var posts = window.COLUMNS || [];
  var list = document.getElementById('colList');
  var items = document.getElementById('colItems');
  var post = document.getElementById('colPost');

  function fmt(d) { return d.replace(/-/g, '. '); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  if (!posts.length) items.appendChild(el('li', 'col-empty', '아직 올라온 글이 없습니다.'));
  posts.forEach(function (p) {
    var li = el('li'), a = el('a');
    a.href = '#' + p.id;
    var t = el('time', null, fmt(p.date)); t.dateTime = p.date;
    var box = el('div');
    if (p.category) box.appendChild(el('b', null, p.category));
    box.appendChild(el('h2', null, p.title));
    if (p.summary) box.appendChild(el('p', null, p.summary));
    a.appendChild(t); a.appendChild(box); li.appendChild(a); items.appendChild(li);
  });

  function show() {
    var id = decodeURIComponent(location.hash.slice(1));
    var p = posts.filter(function (x) { return x.id === id; })[0];
    if (!p) { list.hidden = false; post.hidden = true; document.title = '오즈네이쳐 | 칼럼'; return; }
    list.hidden = true; post.hidden = false;
    var meta = document.getElementById('postMeta'); meta.textContent = '';
    if (p.category) meta.appendChild(el('b', null, p.category));
    meta.appendChild(document.createTextNode(fmt(p.date)));
    document.getElementById('postTitle').textContent = p.title;
    var body = document.getElementById('postBody'); body.textContent = '';
    (p.body || []).forEach(function (line) {
      if (line.indexOf('## ') === 0) body.appendChild(el('h2', null, line.slice(3)));
      else body.appendChild(el('p', null, line));
    });
    document.title = p.title + ' | 오즈네이쳐 칼럼';
    window.scrollTo(0, 0);
  }
  // 네이버 블로그 최신 글 3개 (js/blog-feed.js 는 매일 자동으로 새로 만들어짐)
  var blogBox = document.getElementById('blogLatest');
  if (blogBox) {
    var feed = (window.BLOG_POSTS || []).slice(0, 3);
    if (!feed.length) {
      var li = el('li', 'bl-empty');
      li.appendChild(document.createTextNode('최신 글은 '));
      var a = el('a', null, '네이버 블로그'); a.href = 'https://blog.naver.com/oznatureno1'; a.target = '_blank'; a.rel = 'noopener';
      li.appendChild(a); li.appendChild(document.createTextNode('에서 보실 수 있습니다.'));
      blogBox.appendChild(li);
    }
    feed.forEach(function (p) {
      var li = el('li'), a = el('a');
      a.href = p.link; a.target = '_blank'; a.rel = 'noopener';
      var t = el('time', null, fmt(p.date)); t.dateTime = p.date;
      a.appendChild(t); a.appendChild(el('strong', null, p.title));
      if (p.summary) a.appendChild(el('p', null, p.summary));
      a.appendChild(el('i', null, '블로그에서 읽기 →'));
      li.appendChild(a); blogBox.appendChild(li);
    });
  }

  window.addEventListener('hashchange', show);
  show();
})();
