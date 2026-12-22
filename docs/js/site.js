// 오즈네이쳐 홈페이지 공통 동작
(function () {
  // '동작 줄이기'(윈도우 애니메이션 끄기, 아이폰 동작 줄이기)를 켠 기기에서도
  // 영상·숫자·페이드는 그대로 보여 주고, 위아래로 움직이는 정도만 없앰
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var move = reduce ? 0 : 1;

  // 사진이 아직 없으면 '사진 자리' 안내를 보여 줌
  document.querySelectorAll('.photo img').forEach(function (img) {
    function empty() { img.closest('.photo').classList.add('is-empty'); }
    if (img.complete && img.naturalWidth === 0) empty();
    img.addEventListener('error', empty);
  });

  // 첫 화면 영상: 소리 없이 자동 재생. 저전력 모드 등으로 자동 재생이 막히면
  // 화면을 처음 만지거나 스크롤할 때 바로 재생
  document.querySelectorAll('video[autoplay]').forEach(function (v) {
    v.muted = true; v.defaultMuted = true; v.playsInline = true;
    function tryPlay() { var r = v.play(); if (r && r.catch) r.catch(function () {}); }
    tryPlay();
    v.addEventListener('canplay', tryPlay, { once: true });
    ['touchstart', 'pointerdown', 'scroll', 'keydown'].forEach(function (ev) {
      window.addEventListener(ev, function once() { if (v.paused) tryPlay(); window.removeEventListener(ev, once); }, { passive: true });
    });
    document.addEventListener('visibilitychange', function () { if (!document.hidden && v.paused) tryPlay(); });
  });

  // 휴대폰: 지금 페이지 메뉴가 보이도록 가로 위치 맞춤
  var nav = document.getElementById('nav');
  var active = nav && nav.querySelector('.is-active');
  if (active && nav.scrollWidth > nav.clientWidth) {
    nav.scrollLeft = active.offsetLeft - nav.clientWidth / 2 + active.offsetWidth / 2;
  }

  // 스크롤 등장
  var reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('is-in'); });
  }

  // 숫자: 화면에 닿으면 무작위로 돌다가 진짜 숫자에서 멈춤
  function runCount(el) {
    var chars = el.dataset.to.split('');
    var order = 0, start = performance.now();
    var lockAt = chars.map(function (c) { return /\d/.test(c) ? 700 + (order++) * 230 : 0; });
    (function tick(now) {
      var t = now - start, done = true;
      el.textContent = chars.map(function (c, i) {
        if (!/\d/.test(c) || t >= lockAt[i]) return c;
        done = false;
        return String(Math.floor(Math.random() * 10));
      }).join('');
      if (!done) setTimeout(function () { requestAnimationFrame(tick); }, 45);
    })(start);
  }
  if ('IntersectionObserver' in window) {
    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { runCount(e.target); cio.unobserve(e.target); }
      });
    }, { threshold: 0.6 });
    document.querySelectorAll('.count').forEach(function (el) { cio.observe(el); });
  }

  // 주제가 바뀌는 곳의 페이드: 첫 화면이 사라지고, 큰 사진 띠가 나타났다 사라짐
  {
    var heroInner = document.getElementById('heroInner');
    var bleed = document.getElementById('bleed');
    var ticking = false;
    function clamp(v) { return Math.max(0, Math.min(1, v)); }
    // 페이지마다 핵심 부분: 화면에 들어오며 천천히 나타나고, 위로 지나가며 부드럽게 사라짐
    var fxEls = Array.prototype.slice.call(document.querySelectorAll(
      '.sec-head, .trust-top, .ceo .wrap, .call .wrap, .visit-box, .channels, .client-grid, .steps-photo, main > .hero > .wrap:not(#heroInner)'
    ));
    fxEls.forEach(function (el) {
      el.classList.add('fx');
      el.querySelectorAll('.reveal').forEach(function (r) { r.classList.add('is-in'); });
      if (el.classList.contains('reveal')) el.classList.add('is-in');
    });
    var headH = (document.querySelector('.header') || { offsetHeight: 0 }).offsetHeight;
    function ease(t) { return 1 - Math.pow(1 - t, 3); }
    function fades() {
      ticking = false;
      var vh = window.innerHeight;
      fxEls.forEach(function (el) {
        var r = el.getBoundingClientRect();
        var enter = ease(clamp((vh - r.top) / (vh * 0.38)));
        var leave = ease(clamp((r.bottom - headH) / (vh * 0.32)));
        var o = Math.min(enter, leave);
        el.style.opacity = o.toFixed(3);
        el.style.transform = 'translateY(' + (((1 - enter) * 48 - (1 - leave) * 24) * move).toFixed(1) + 'px)';
      });
      if (heroInner) {
        var p = clamp((window.scrollY - vh * 0.2) / (vh * 0.7));
        heroInner.style.opacity = 1 - p;
        heroInner.style.transform = 'translateY(' + (-50 * p * move) + 'px)';
      }
      if (bleed) {
        var r = bleed.getBoundingClientRect();
        var o = Math.min(clamp((vh - r.top) / (vh * 0.75)), clamp(r.bottom / (vh * 0.75)));
        bleed.querySelector('.photo').style.opacity = o;
        bleed.querySelector('.wrap').style.opacity = o;
      }
    }
    fades();
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(fades); }
    }, { passive: true });
  }

  // HACCP 인증서 보기 (팝업)
  var dlg = document.getElementById('certDialog'), openBtn = document.getElementById('certOpen');
  if (dlg && openBtn && dlg.showModal) {
    openBtn.addEventListener('click', function () { dlg.showModal(); });
    document.getElementById('certClose').addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  } else if (openBtn) {
    openBtn.addEventListener('click', function () { window.open('img/haccp-cert.png', '_blank'); });
  }

  // 견적 요청: 보낸 뒤 이 사이트의 한국어 접수 안내 페이지로 돌아오게 함
  var qNext = document.getElementById('q-next');
  if (qNext && /^https?:/.test(location.protocol)) {
    qNext.value = location.href.split('#')[0].split('?')[0].replace(/quote(\.html)?$/, 'thanks.html');
  }

  // 견적 요청 보내기: 메일 서비스가 실제로 받아 준 경우에만 접수 안내 페이지로 이동.
  // 받지 못하면 그 자리에서 알리고 전화·카카오톡을 안내 (문의가 조용히 사라지지 않게)
  var qForm = document.getElementById('quoteForm');
  if (qForm && window.fetch && window.FormData) {
    var qBtn = qForm.querySelector('.quote-submit');
    var qStatus = document.getElementById('quoteStatus');
    var qBtnText = qBtn ? qBtn.textContent : '';
    function qSay(msg, bad) {
      if (!qStatus) return;
      qStatus.textContent = msg;
      qStatus.classList.toggle('is-error', !!bad);
    }
    qForm.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!qForm.reportValidity()) return;
      var endpoint = qForm.action.replace('formsubmit.co/', 'formsubmit.co/ajax/');
      var done = false;
      var ctrl = window.AbortController ? new AbortController() : null;
      var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, 120000);
      qBtn.disabled = true; qBtn.textContent = '보내는 중입니다…';
      qSay('잠시만 기다려 주세요. 길게는 1분 정도 걸릴 수 있습니다.');
      fetch(endpoint, { method: 'POST', headers: { Accept: 'application/json' }, body: new FormData(qForm), referrerPolicy: 'no-referrer-when-downgrade', signal: ctrl ? ctrl.signal : undefined })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          if (data && (data.success === true || data.success === 'true')) {
            done = true;
            location.href = (qNext && qNext.value) || 'thanks.html';
          } else { throw new Error(data && data.message || 'not accepted'); }
        })
        .catch(function () {
          if (done) return;
          qSay('죄송합니다. 지금은 견적 요청을 보내지 못했습니다. 전화(043-235-2345) 또는 카카오톡으로 연락 주시면 바로 안내해 드리겠습니다.', true);
        })
        .then(function () {
          clearTimeout(timer);
          if (!done) { qBtn.disabled = false; qBtn.textContent = qBtnText; }
        });
    });
  }
})();
