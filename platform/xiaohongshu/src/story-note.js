/* Only bundled into the Xiaohongshu edition. */
(function () {
  var brand = '七侠镇往事馆';
  function wrap(ctx, text, width, limit) {
    var lines = [], line = '';
    Array.from(text).forEach(function (c) {
      if (line && ctx.measureText(line + c).width > width) { lines.push(line); line = ''; }
      line += c;
    });
    if (line) lines.push(line);
    if (lines.length > limit) lines[limit - 1] = lines[limit - 1].slice(0, -1) + '…';
    return lines.slice(0, limit);
  }
  window.mountStoryNote = function (panel, item) {
    var illustration = item.illustrations && item.illustrations[0];
    if (!illustration) return;
    var box = document.createElement('section');
    box.className = 'story-note';
    box.innerHTML = '<button type="button" class="story-note-open" aria-expanded="false">带走这段往事</button>' +
      '<div class="story-note-preview" hidden><canvas width="720" height="960" role="img" aria-label="竖版故事卡片预览"></canvas>' +
      '<div class="story-note-copy"><strong>小红书笔记预览</strong><p class="note-title"></p><p class="note-body"></p>' +
      '<button class="story-note-send" type="button" disabled>发笔记</button><p class="note-status" role="status"></p></div></div>';
    var heading = panel.querySelector('.story-reading-header') || panel.querySelector('.lead');
    if (heading) heading.insertAdjacentElement('afterend', box); else panel.appendChild(box);
    var open = box.querySelector('.story-note-open'), preview = box.querySelector('.story-note-preview');
    var canvas = box.querySelector('canvas'), ctx = canvas.getContext('2d');
    var send = box.querySelector('.story-note-send'), status = box.querySelector('.note-status');
    var api = window.xhs && window.xhs.miniTool;
    var canPost = api && typeof api.postNote === 'function';
    var title = Array.from(item.title).slice(0, 20).join('');
    var content = '在《' + brand + '》翻到一段往事：' + item.title + '。\n' + (item.summary || '') + '\n\n#七侠镇往事馆 #武林外传';
    content = Array.from(content).slice(0, 1000).join('');
    box.querySelector('.note-title').textContent = title;
    box.querySelector('.note-body').textContent = content;
    var ready = false, loading = false;
    open.addEventListener('click', function () {
      preview.hidden = !preview.hidden;
      open.setAttribute('aria-expanded', String(!preview.hidden));
      open.textContent = preview.hidden ? '带走这段往事' : '收起分享卡片';
      if (preview.hidden || ready || loading) return;
      loading = true; status.textContent = '正在绘制卡片…';
      var art = new Image();
      art.onload = function () {
        ctx.fillStyle = '#f1e4ce'; ctx.fillRect(0, 0, 720, 960);
        ctx.strokeStyle = '#a78760'; ctx.lineWidth = 2; ctx.strokeRect(22, 22, 676, 916);
        ctx.fillStyle = '#893f34'; ctx.font = 'bold 28px serif'; ctx.fillText(brand, 48, 72);
        ctx.fillStyle = '#725b46'; ctx.font = '22px sans-serif'; ctx.fillText('客栈手记', 48, 108);
        ctx.fillStyle = '#392b24'; ctx.font = 'bold 43px serif';
        wrap(ctx, item.title, 620, 2).forEach(function (l, i) { ctx.fillText(l, 48, 167 + i * 52); });
        ctx.fillStyle = '#35251f'; ctx.fillRect(48, 257, 624, 430);
        var scale = Math.min(624 / art.naturalWidth, 430 / art.naturalHeight);
        var w = art.naturalWidth * scale, h = art.naturalHeight * scale;
        ctx.drawImage(art, (720 - w) / 2, 257 + (430 - h) / 2, w, h);
        ctx.fillStyle = '#4d3c2d'; ctx.font = '25px sans-serif';
        wrap(ctx, item.summary || '', 624, 4).forEach(function (l, i) { ctx.fillText(l, 48, 744 + i * 37); });
        ctx.fillStyle = '#80644d'; ctx.font = '21px sans-serif'; ctx.fillText('场景插画 · 非官方同人创作', 48, 901);
        ready = true; loading = false; send.disabled = !canPost;
        status.textContent = canPost ? '打开编辑页后，你可以修改或取消。' : '浏览器可预览卡片，发笔记请在小红书 App 内体验。';
      };
      art.onerror = function () { loading = false; status.textContent = '场景图没有加载成功，收起后重新打开可重试。'; };
      art.src = illustration.image;
    });
    send.addEventListener('click', async function () {
      if (!canPost || !ready || send.disabled) return;
      send.disabled = true; status.textContent = '正在打开笔记编辑页…';
      try {
        await api.postNote({title:title, content:content, pageType:'photo_publish', mediaInfo:{image_resources:[{url:canvas.toDataURL('image/jpeg', .9)}]}});
        status.textContent = '已结束本次笔记操作。';
      } catch (_) {
        status.textContent = '未完成笔记操作。可以重试，或继续浏览。';
      } finally { send.disabled = false; }
    });
  };
})();
