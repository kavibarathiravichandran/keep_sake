(function () {
  'use strict';

  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.content : '';
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text == null ? '' : String(text);
    return div.innerHTML;
  }

  function showToast(message, isError = false) {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast${isError ? ' error' : ''}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3200);
  }

  async function postJson(url, payload = {}) {
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCsrfToken(),
      },
      body: JSON.stringify(payload),
    });
    if (res.redirected && res.url.includes('/login')) {
      window.location.href = res.url;
      return null;
    }
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Action failed');
    return data;
  }

  function renderAvatar(user, sizeClass = '') {
    if (user.avatar_url) {
      return `<span class="avatar ${sizeClass}" style="background:${escapeHtml(user.avatar_color)}"><img src="${escapeHtml(user.avatar_url)}" alt="${escapeHtml(user.name)}"></span>`;
    }
    return `<span class="avatar ${sizeClass}" style="background:${escapeHtml(user.avatar_color)}">${escapeHtml(user.initials)}</span>`;
  }

  function buildNoteHtml(note) {
    const delBtn = note.can_delete
      ? `<button type="button" class="icon-action" data-note-delete="${note.id}" title="Remove note">&times;</button>`
      : '';
    return `
      <div class="note-item" data-note-id="${note.id}">
        <a href="${escapeHtml(note.author.studio_url)}">${renderAvatar(note.author, 'avatar-sm')}</a>
        <div style="flex:1; min-width:0;">
          <div style="display:flex; justify-content:space-between; gap:6px; align-items:center;">
            <span style="font-size:12.5px; font-weight:700;">${escapeHtml(note.author.name)} <span style="font-weight:400; opacity:.7;">@${escapeHtml(note.author.username)} &middot; ${escapeHtml(note.created_at)}</span></span>
            ${delBtn}
          </div>
          <p style="margin:2px 0 0; font-size:13.5px; white-space:pre-wrap;">${escapeHtml(note.content)}</p>
        </div>
      </div>
    `;
  }

  function buildKeepsakeHtml(item) {
    const mediaHtml = item.media_src
      ? `<div class="keepsake-media"><img src="${escapeHtml(item.media_src)}" alt="Keepsake photo" loading="lazy"></div>`
      : '';
    const titleHtml = item.title
      ? `<h3 class="keepsake-title" data-keepsake-title>${escapeHtml(item.title)}</h3>`
      : '';
    const ownerHtml = item.can_edit
      ? `
        <button type="button" class="icon-action" data-pin-btn="${item.id}" title="Pin to Studio">Pin</button>
        <button type="button" class="icon-action" data-edit-btn="${item.id}">Edit</button>
        <button type="button" class="icon-action" data-delete-btn="${item.id}">Delete</button>
      `
      : '';
    return `
      <article class="keepsake-card style-${escapeHtml(item.card_style)} tint-${escapeHtml(item.paper_tint)}" data-keepsake-id="${item.id}">
        <div class="keepsake-head">
          <a href="${escapeHtml(item.author.studio_url)}" class="keepsake-author">
            ${renderAvatar(item.author)}
            <div>
              <div class="keepsake-author-name">${escapeHtml(item.author.name)}</div>
              <div class="keepsake-author-meta">@${escapeHtml(item.author.username)} &middot; ${escapeHtml(item.created_at)}</div>
            </div>
          </a>
          <span class="mood-badge">#${escapeHtml(item.mood_tag)}</span>
        </div>

        ${mediaHtml}
        ${titleHtml}
        <p class="keepsake-caption" data-keepsake-caption>${escapeHtml(item.caption)}</p>

        <div class="keepsake-footer">
          <div class="keepsake-actions">
            <button type="button" class="icon-action" data-like-btn="${item.id}">
              <span>&hearts;</span>
              <span data-like-count>${item.likes_count}</span>
            </button>
            <button type="button" class="icon-action" data-notes-toggle="${item.id}">
              <span>Notes</span>
              <span data-note-count>${item.notes_count}</span>
            </button>
            <a href="${escapeHtml(item.detail_url)}" class="icon-action">Open</a>
          </div>
          <div class="keepsake-actions">${ownerHtml}</div>
        </div>

        <div class="notes-drawer" id="notes-${item.id}" hidden>
          <div class="notes-list" data-notes-list></div>
          <form class="note-form" data-note-form="${item.id}">
            <input type="text" class="input" name="content" placeholder="Leave a gallery note..." maxlength="500" required>
            <button type="submit" class="btn btn-dark btn-sm">Add</button>
          </form>
        </div>
      </article>
    `;
  }

  // Composer Toggle & Live Card Preview
  const composerToggleBtn = document.getElementById('toggle-composer-btn');
  const composerPanel = document.getElementById('composer-panel');
  if (composerToggleBtn && composerPanel) {
    composerToggleBtn.addEventListener('click', () => {
      composerPanel.hidden = !composerPanel.hidden;
      if (!composerPanel.hidden) {
        composerPanel.querySelector('textarea[name="caption"]')?.focus();
      }
    });
  }

  const composerForm = document.getElementById('keepsake-composer-form');
  if (composerForm) {
    const previewCard = document.getElementById('live-preview-card');
    const previewTitle = document.getElementById('preview-title');
    const previewCaption = document.getElementById('preview-caption');
    const previewMood = document.getElementById('preview-mood');
    const previewMediaWrap = document.getElementById('preview-media-wrap');
    const previewImg = document.getElementById('preview-media-img');

    const titleInput = composerForm.querySelector('input[name="title"]');
    const captionInput = composerForm.querySelector('textarea[name="caption"]');
    const styleSelect = composerForm.querySelector('select[name="card_style"]');
    const tintSelect = composerForm.querySelector('select[name="paper_tint"]');
    const moodSelect = composerForm.querySelector('select[name="mood_tag"]');
    const fileInput = composerForm.querySelector('input[name="image"]');
    const urlInput = composerForm.querySelector('input[name="image_url"]');

    function refreshPreview() {
      if (!previewCard) return;
      const styleVal = styleSelect ? styleSelect.value : 'polaroid';
      const tintVal = tintSelect ? tintSelect.value : 'cream';
      const moodVal = moodSelect ? moodSelect.value : 'daily';

      previewCard.className = `keepsake-card style-${styleVal} tint-${tintVal}`;
      if (previewMood) previewMood.textContent = `#${moodVal}`;

      const t = titleInput ? titleInput.value.trim() : '';
      if (previewTitle) {
        previewTitle.textContent = t;
        previewTitle.hidden = !t;
      }
      if (previewCaption) {
        const c = captionInput ? captionInput.value.trim() : '';
        previewCaption.textContent = c || 'Your keepsake story will appear here as you type...';
      }
    }

    [titleInput, captionInput, styleSelect, tintSelect, moodSelect].forEach((el) => {
      if (el) el.addEventListener('input', refreshPreview);
      if (el) el.addEventListener('change', refreshPreview);
    });

    if (fileInput && previewMediaWrap && previewImg) {
      fileInput.addEventListener('change', () => {
        const file = fileInput.files && fileInput.files[0];
        if (file) {
          previewImg.src = URL.createObjectURL(file);
          previewMediaWrap.hidden = false;
        }
      });
    }

    if (urlInput && previewMediaWrap && previewImg) {
      urlInput.addEventListener('input', () => {
        const url = urlInput.value.trim();
        if (url && !(fileInput && fileInput.files.length)) {
          previewImg.src = url;
          previewMediaWrap.hidden = false;
        } else if (!url && !(fileInput && fileInput.files.length)) {
          previewMediaWrap.hidden = true;
        }
      });
    }

    composerForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      const submitBtn = composerForm.querySelector('button[type="submit"]');
      submitBtn.disabled = true;
      try {
        const formData = new FormData(composerForm);
        const res = await fetch(composerForm.action, {
          method: 'POST',
          headers: { 'X-CSRFToken': getCsrfToken() },
          body: formData,
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Could not pin keepsake.');

        const wall = document.getElementById('scrapbook-wall');
        if (wall) {
          const empty = wall.parentElement.querySelector('.empty-wall');
          if (empty) empty.remove();
          wall.insertAdjacentHTML('afterbegin', buildKeepsakeHtml(data.keepsake));
        }

        composerForm.reset();
        if (previewMediaWrap) previewMediaWrap.hidden = true;
        refreshPreview();
        if (composerPanel) composerPanel.hidden = true;
        showToast('Pinned to the Keepsake wall!');
      } catch (err) {
        showToast(err.message, true);
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Wall Grid / Stream Layout Toggle
  const wallEl = document.getElementById('scrapbook-wall');
  const layoutBtn = document.getElementById('toggle-layout-btn');
  if (wallEl && layoutBtn) {
    const savedMode = localStorage.getItem('keepsake_layout') || 'grid';
    if (savedMode === 'stream') {
      wallEl.classList.add('stream-mode');
      layoutBtn.textContent = 'Grid View';
    }
    layoutBtn.addEventListener('click', () => {
      const isStream = wallEl.classList.toggle('stream-mode');
      localStorage.setItem('keepsake_layout', isStream ? 'stream' : 'grid');
      layoutBtn.textContent = isStream ? 'Grid View' : 'Stream View';
    });
  }

  function syncFollowButtons(username, isFollowing) {
    document.querySelectorAll(`[data-follow-btn="${CSS.escape(username)}"]`).forEach((btn) => {
      btn.textContent = isFollowing ? 'In Circle' : 'Follow';
      btn.classList.toggle('btn-following', isFollowing);
      btn.classList.toggle('btn-primary', !isFollowing);
    });
  }

  // Global Click Delegation
  document.addEventListener('click', async (event) => {
    const likeBtn = event.target.closest('[data-like-btn]');
    if (likeBtn) {
      const id = likeBtn.dataset.likeBtn;
      try {
        const data = await postJson(`/api/keepsakes/${id}/like/`);
        if (!data) return;
        likeBtn.classList.toggle('liked', data.liked);
        const count = likeBtn.querySelector('[data-like-count]');
        if (count) count.textContent = String(data.likes_count);
      } catch (err) {
        showToast(err.message, true);
      }
      return;
    }

    const pinBtn = event.target.closest('[data-pin-btn]');
    if (pinBtn) {
      const id = pinBtn.dataset.pinBtn;
      try {
        const data = await postJson(`/api/keepsakes/${id}/pin/`);
        if (!data) return;
        document.querySelectorAll('[data-pin-btn]').forEach((b) => {
          b.classList.remove('pinned');
          b.textContent = 'Pin';
        });
        if (data.pinned) {
          pinBtn.classList.add('pinned');
          pinBtn.textContent = 'Pinned';
          showToast('Pinned as your Studio highlight!');
        } else {
          showToast('Unpinned from Studio highlight.');
        }
      } catch (err) {
        showToast(err.message, true);
      }
      return;
    }

    const followBtn = event.target.closest('[data-follow-btn]');
    if (followBtn) {
      const username = followBtn.dataset.followBtn;
      followBtn.disabled = true;
      try {
        const data = await postJson(`/api/studios/${encodeURIComponent(username)}/follow/`);
        if (!data) return;
        syncFollowButtons(username, data.following);

        const studioFollowers = document.getElementById('studio-followers-count');
        if (studioFollowers && studioFollowers.dataset.studioUsername === username) {
          studioFollowers.textContent = String(data.followers_count);
        }
        const creatorFollowers = document.querySelector(`[data-creator-followers="${CSS.escape(username)}"]`);
        if (creatorFollowers) {
          creatorFollowers.textContent = `${data.followers_count} followers`;
        }
      } catch (err) {
        showToast(err.message, true);
      } finally {
        followBtn.disabled = false;
      }
      return;
    }

    const notesToggle = event.target.closest('[data-notes-toggle]');
    if (notesToggle) {
      const id = notesToggle.dataset.notesToggle;
      const drawer = document.getElementById(`notes-${id}`);
      if (drawer) {
        drawer.hidden = !drawer.hidden;
        if (!drawer.hidden) drawer.querySelector('input[name="content"]')?.focus();
      }
      return;
    }

    const noteDel = event.target.closest('[data-note-delete]');
    if (noteDel) {
      const noteId = noteDel.dataset.noteDelete;
      try {
        const data = await postJson(`/api/notes/${noteId}/delete/`);
        if (!data) return;
        const card = noteDel.closest('[data-keepsake-id]');
        noteDel.closest('[data-note-id]')?.remove();
        if (card) {
          const count = card.querySelector('[data-note-count]');
          if (count) count.textContent = String(data.notes_count);
        }
        showToast('Note removed.');
      } catch (err) {
        showToast(err.message, true);
      }
      return;
    }

    const delBtn = event.target.closest('[data-delete-btn]');
    if (delBtn) {
      const id = delBtn.dataset.deleteBtn;
      if (!window.confirm('Remove this keepsake from the wall?')) return;
      try {
        await postJson(`/api/keepsakes/${id}/delete/`);
        delBtn.closest('[data-keepsake-id]')?.remove();
        showToast('Keepsake removed.');
        if (window.location.pathname === `/keepsake/${id}/`) {
          window.location.href = '/';
        }
      } catch (err) {
        showToast(err.message, true);
      }
      return;
    }

    const editBtn = event.target.closest('[data-edit-btn]');
    if (editBtn) {
      const id = editBtn.dataset.editBtn;
      const card = editBtn.closest('[data-keepsake-id]');
      const captionEl = card?.querySelector('[data-keepsake-caption]');
      if (!card || !captionEl || card.querySelector('.inline-edit-box')) return;

      const titleEl = card.querySelector('[data-keepsake-title]');
      const oldTitle = titleEl ? titleEl.textContent : '';
      const oldCaption = captionEl.textContent;
      captionEl.hidden = true;
      if (titleEl) titleEl.hidden = true;

      const box = document.createElement('div');
      box.className = 'inline-edit-box';
      box.style.display = 'flex';
      box.style.flexDirection = 'column';
      box.style.gap = '8px';
      box.innerHTML = `
        <input type="text" class="input" placeholder="Title (optional)" maxlength="120">
        <textarea class="input" rows="3" maxlength="1000"></textarea>
        <div style="display:flex; gap:6px; justify-content:flex-end;">
          <button type="button" class="btn btn-outline btn-sm" data-cancel>Cancel</button>
          <button type="button" class="btn btn-primary btn-sm" data-save>Save</button>
        </div>
      `;
      box.querySelector('input').value = oldTitle;
      box.querySelector('textarea').value = oldCaption;
      captionEl.insertAdjacentElement('afterend', box);

      box.querySelector('[data-cancel]').addEventListener('click', () => {
        box.remove();
        captionEl.hidden = false;
        if (titleEl) titleEl.hidden = false;
      });

      box.querySelector('[data-save]').addEventListener('click', async () => {
        const nextTitle = box.querySelector('input').value.trim();
        const nextCaption = box.querySelector('textarea').value.trim();
        try {
          const data = await postJson(`/api/keepsakes/${id}/edit/`, {
            title: nextTitle,
            caption: nextCaption,
          });
          captionEl.textContent = data.caption;
          captionEl.hidden = false;
          if (titleEl) {
            titleEl.textContent = data.title;
            titleEl.hidden = !data.title;
          } else if (data.title) {
            captionEl.insertAdjacentHTML('beforebegin', `<h3 class="keepsake-title" data-keepsake-title>${escapeHtml(data.title)}</h3>`);
          }
          box.remove();
          showToast('Keepsake updated.');
        } catch (err) {
          showToast(err.message, true);
        }
      });
      return;
    }

    const connTrigger = event.target.closest('[data-connections-trigger]');
    if (connTrigger) {
      openConnectionsModal(connTrigger.dataset.username, connTrigger.dataset.connectionsTrigger);
    }
  });

  // Note Submission
  document.addEventListener('submit', async (event) => {
    const noteForm = event.target.closest('[data-note-form]');
    if (!noteForm) return;
    event.preventDefault();
    const id = noteForm.dataset.noteForm;
    const input = noteForm.querySelector('input[name="content"]');
    const content = input ? input.value.trim() : '';
    if (!content) return;

    const btn = noteForm.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const data = await postJson(`/api/keepsakes/${id}/notes/`, { content });
      if (!data) return;
      const card = noteForm.closest('[data-keepsake-id]');
      card?.querySelector('[data-notes-list]')?.insertAdjacentHTML('beforeend', buildNoteHtml(data.note));
      const count = card?.querySelector('[data-note-count]');
      if (count) count.textContent = String(data.notes_count);
      input.value = '';
    } catch (err) {
      showToast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  // Connections Modal
  const modal = document.getElementById('connections-modal');
  const modalTitle = document.getElementById('connections-modal-title');
  const modalBody = document.getElementById('connections-modal-body');
  const modalClose = document.getElementById('connections-modal-close');

  if (modal && modalClose) {
    modalClose.addEventListener('click', () => { modal.hidden = true; });
    modal.addEventListener('click', (e) => { if (e.target === modal) modal.hidden = true; });
  }

  async function openConnectionsModal(username, mode) {
    if (!modal || !modalTitle || !modalBody) return;
    modalTitle.textContent = mode === 'followers' ? 'Studio Followers' : 'In Circle (Following)';
    modalBody.innerHTML = '<div style="text-align:center; padding:20px;">Loading...</div>';
    modal.hidden = false;

    try {
      const res = await fetch(`/api/studios/${encodeURIComponent(username)}/connections/`);
      const data = await res.json();
      const list = data[mode] || [];
      if (!list.length) {
        modalBody.innerHTML = '<div style="text-align:center; padding:20px; color:var(--ink-muted);">Nobody here yet.</div>';
        return;
      }
      modalBody.innerHTML = list
        .map((u) => {
          const btn = u.is_self
            ? ''
            : `<button type="button" class="btn btn-sm ${u.is_following ? 'btn-following' : 'btn-primary'}" data-follow-btn="${escapeHtml(u.username)}">${u.is_following ? 'In Circle' : 'Follow'}</button>`;
          return `
            <div style="display:flex; align-items:center; justify-content:space-between; gap:10px;">
              <a href="${escapeHtml(u.studio_url)}" style="display:flex; align-items:center; gap:10px; min-width:0;">
                ${renderAvatar(u)}
                <div>
                  <div style="font-weight:700; font-size:14px;">${escapeHtml(u.name)}</div>
                  <div style="font-size:12px; color:var(--ink-muted);">@${escapeHtml(u.username)} &middot; ${escapeHtml(u.studio_title)}</div>
                </div>
              </a>
              ${btn}
            </div>
          `;
        })
        .join('');
    } catch (err) {
      modalBody.innerHTML = '<div style="text-align:center; padding:20px;">Failed to load studios.</div>';
    }
  }
})();
