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
  window.addEventListener('hashchange', show);
  show();
})();
