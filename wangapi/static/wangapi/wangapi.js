(function () {

    document.addEventListener('click', function (e) {
        var btn = e.target.closest('.sh-btn');
        if (!btn) return;

        var url = btn.dataset.url;

        if (!url) {
            console.error('Share URL is missing.');
            return;
        }

        if (navigator.clipboard && window.isSecureContext) {
            navigator.clipboard.writeText(
                new URL(url, window.location.href).href
            )
            .then(function () {
                showCopyMessage(btn);
            })
            .catch(function (error) {
                console.error('Copy failed:', error);
                window.prompt('Copy this link:', url);
            });
        } else {
            window.prompt('Copy this link:', url);
        }
    });

    function showCopyMessage(btn) {
        var message = btn.querySelector('.copy-message');

        if (!message) return;

        message.textContent = 'Link copied!';
        message.classList.add('show');

        setTimeout(function () {
            message.classList.remove('show');
        }, 2000);
    }

    function scrollToPost() {
        if (!window.location.hash) return;

        var id = decodeURIComponent(
            window.location.hash.substring(1)
        );

        var target = document.getElementById(id);

        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'center'
            });
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', scrollToPost);
    } else {
        scrollToPost();
    }

})();
(function () {
    var root = document.getElementById('wn-root');
    if (!root) return;

    var authed = root.dataset.auth === '1';
    var toast = document.getElementById('wn-toast');
    var toastText = toast.querySelector('.wn-toast-text');
    var toastLink = document.getElementById('wn-toast-link');
    var toastTimer;

    function showToast(text, withLink) {
        toastText.textContent = text;
        toastLink.hidden = !withLink;
        if (withLink) {
            toastLink.href = root.dataset.registerUrl + '?next=' +
                encodeURIComponent(location.pathname + location.search);
        }
        toast.hidden = false;
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () { toast.hidden = true; }, 5000);
    }

    var SIGN_UP_TEXT = 'Sign up to save posts. It only takes a username and a password.';

    function post(params) {
        return fetch(root.dataset.toggleUrl, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'X-CSRFToken': root.dataset.csrf,
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: new URLSearchParams(params)
        }).then(function (r) {
            if (!r.ok) { throw r; }
            return r.json();
        });
    }

    var userBtn = document.getElementById('wn-user');
    var menu = document.getElementById('wn-menu');

    function closeMenu() {
        if (!menu) return;
        menu.hidden = true;
        if (userBtn) {
        userBtn.setAttribute('aria-expanded', 'false');
    }
    }

    if (userBtn && menu) {
        userBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            closeNotifs();  
            var opening = menu.hidden;
            menu.hidden = !opening;
            userBtn.setAttribute('aria-expanded', opening ? 'true' : 'false');
        });
        document.addEventListener('click', function (e) {
            if (!menu.contains(e.target)) closeMenu();
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') closeMenu();
        });
    }

    var mobileToggle = document.getElementById('mobile-menu-toggle');
    var mobileMenu = document.getElementById('mobile-menu');
    var mobileOverlay = document.getElementById('mobile-menu-overlay');
    var mobileClose = document.getElementById('mobile-menu-close');

    function closeMobileMenu() {
        if (!mobileToggle || !mobileMenu) return;

        mobileMenu.hidden = true;

        if (mobileOverlay) {
            mobileOverlay.hidden = true;
        }

        mobileToggle.setAttribute('aria-expanded', 'false');
        mobileToggle.setAttribute('aria-label', 'Open menu');

        document.body.style.overflow = '';
    }

    function openMobileMenu() {
        mobileMenu.hidden = false;

        if (mobileOverlay) {
            mobileOverlay.hidden = false;
        }

        mobileToggle.setAttribute('aria-expanded', 'true');
        mobileToggle.setAttribute('aria-label', 'Close menu');

        document.body.style.overflow = 'hidden';
    }

    if (mobileToggle && mobileMenu) {
        mobileToggle.addEventListener('click', function (e) {
            e.stopPropagation();
            closeNotifs();

            if (mobileMenu.hidden) {
                openMobileMenu();
            } else {
                closeMobileMenu();
            }
        });

        if (mobileClose) {
            mobileClose.addEventListener('click', closeMobileMenu);
        }

        if (mobileOverlay) {
            mobileOverlay.addEventListener('click', closeMobileMenu);
        }

        document.addEventListener('click', function (e) {
            if (mobileMenu.hidden) return;

            if (
                !mobileMenu.contains(e.target) &&
                !mobileToggle.contains(e.target) &&
                (!mobileOverlay || e.target !== mobileOverlay)
            ) {
                closeMobileMenu();
            }
        });

        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') {
                closeMobileMenu();
            }
        });

        mobileMenu.querySelectorAll('a').forEach(function (link) {
            link.addEventListener('click', closeMobileMenu);
        });
    }
    
    var notifs = document.getElementById('wn-notifs');
    var bells = document.querySelectorAll('.wn-bell');

    function closeNotifs() {
        if (!notifs) return;
        notifs.hidden = true;
        bells.forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
    }

    if (notifs && bells.length) {
        bells.forEach(function (bell) {
            bell.addEventListener('click', function (e) {
                e.stopPropagation();
                var opening = notifs.hidden;
                closeMenu();
                closeMobileMenu();
                notifs.hidden = !opening;
                bells.forEach(function (b) {
                    b.setAttribute('aria-expanded', opening ? 'true' : 'false');
                });
            });
        });
        document.addEventListener('click', function (e) {
            if (!notifs.contains(e.target)) closeNotifs();
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') closeNotifs();
        });
    }

    document.querySelectorAll('[data-autosubmit-toggle]').forEach(function (input) {
        input.addEventListener('change', function () { input.form.submit(); });
    });

    document.querySelectorAll('[data-tabs]').forEach(function (group) {
        var tabs = Array.prototype.slice.call(group.querySelectorAll('[role="tab"]'));
        function select(tab) {
            tabs.forEach(function (t) {
                var on = t === tab;
                t.setAttribute('aria-selected', on ? 'true' : 'false');
                t.tabIndex = on ? 0 : -1;
                document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
            });
        }
        tabs.forEach(function (tab, i) {
            tab.addEventListener('click', function () { select(tab); });
            tab.addEventListener('keydown', function (e) {
                var next = e.key === 'ArrowRight' ? tabs[i + 1] : e.key === 'ArrowLeft' ? tabs[i - 1] : null;
                if (next) { select(next); next.focus(); }
            });
        });
    });
    var markForm = document.querySelector('.wn-notifs-head form');
    if (markForm) {
        markForm.addEventListener('submit', function (e) {
            e.preventDefault();
            var btn = markForm.querySelector('button');
            btn.disabled = true;
            fetch(markForm.action, {
                method: 'POST',
                body: new FormData(markForm),
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                credentials: 'same-origin'
            }).then(function (r) {
                if (!r.ok) throw r;
                document.querySelectorAll('.wn-badge').forEach(function (b) { b.remove(); });
                document.querySelectorAll('.wn-notif.is-unread').forEach(function (n) {
                    n.classList.remove('is-unread');
                });
                bells.forEach(function (b) { b.setAttribute('aria-label', 'Notifications'); });
                markForm.remove();
            }).catch(function () {
                btn.disabled = false;
                showToast("Couldn't mark as read. Try again.", false);
            });
        });
    }
    function paint(btn, saved, count) {
        btn.classList.toggle('is-saved', saved);
        btn.setAttribute('aria-pressed', saved ? 'true' : 'false');
        btn.querySelector('.bm-label').textContent = saved ? 'Nimekumark' : 'Hmmmmmm🤔';
        var c = btn.querySelector('.bm-count');
        c.textContent = count;
        c.hidden = !count;
    }

    document.addEventListener('click', function (e) {
        var btn = e.target.closest('.bm-btn');
        if (!btn) return;

        if (!authed) {
            showToast(SIGN_UP_TEXT, true);
            return;
        }
        if (btn.dataset.busy) return;

        var wasSaved = btn.classList.contains('is-saved');
        var wasCount = parseInt(btn.querySelector('.bm-count').textContent, 10) || 0;
        paint(btn, !wasSaved, Math.max(0, wasCount + (wasSaved ? -1 : 1)));
        btn.dataset.busy = '1';

        post({ kind: btn.dataset.kind, pk: btn.dataset.pk })
            .then(function (d) { paint(btn, d.saved, d.count); })
            .catch(function (r) {
                paint(btn, wasSaved, wasCount);
                if (r && r.status === 401) {
                    showToast(SIGN_UP_TEXT, true);
                } else {
                    showToast("Couldn't save that. Try again.", false);
                }
            })
            .then(function () { delete btn.dataset.busy; });
    });

    var list = document.getElementById('wn-saved');
    var editBtn = document.getElementById('wn-edit');
    var empty = document.getElementById('wn-empty');

    if (list && editBtn) {
        editBtn.addEventListener('click', function () {
            var on = list.classList.toggle('is-editing');
            editBtn.textContent = on ? 'Done' : 'Edit';
        });

        list.addEventListener('click', function (e) {
            var rm = e.target.closest('.wn-remove');
            if (!rm) return;
            rm.disabled = true;
            post({ kind: rm.dataset.kind, pk: rm.dataset.pk, mode: 'remove' })
                .then(function () {
                    rm.closest('.wn-card').remove();
                    if (!list.children.length) {
                        list.hidden = true;
                        editBtn.hidden = true;
                        if (empty) empty.hidden = false;
                    }
                })
                .catch(function () {
                    rm.disabled = false;
                    showToast("Couldn't remove that. Try again.", false);
                });
        });
    }

    document.querySelectorAll('[data-autosubmit]').forEach(function (input) {
        input.addEventListener('change', function () {
            if (input.files.length) input.form.submit();
        });
    });
    document.addEventListener('click', function (e) {
        var btn = e.target.closest('[data-toggle-pass]');
        if (!btn) return;
        var input = btn.parentElement.querySelector('input');
        var show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        btn.classList.toggle('is-on', show);
        btn.setAttribute('aria-pressed', show ? 'true' : 'false');
        btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
    });
    document.addEventListener('click', function (e) {
        var close = e.target.closest('.message-close');
        if (close) close.closest('.message').remove();
    });
    document.querySelectorAll('.plan-messages .message').forEach(function (m) {
        setTimeout(function () { m.remove(); }, 6000);
    });
    
    document.querySelectorAll('[data-autosubmit-toggle]').forEach(function (input) {
        input.addEventListener('change', function () { input.form.submit(); });
    });

    document.querySelectorAll('[data-tabs]').forEach(function (group) {
        var tabs = Array.prototype.slice.call(group.querySelectorAll('[role="tab"]'));
        function select(tab) {
            tabs.forEach(function (t) {
                var on = t === tab;
                t.setAttribute('aria-selected', on ? 'true' : 'false');
                t.tabIndex = on ? 0 : -1;
                document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
            });
        }
        tabs.forEach(function (tab, i) {
            tab.addEventListener('click', function () { select(tab); });
            tab.addEventListener('keydown', function (e) {
                var next = e.key === 'ArrowRight' ? tabs[i + 1] : e.key === 'ArrowLeft' ? tabs[i - 1] : null;
                if (next) { select(next); next.focus(); }
            });
        });
    });

    (function () {
        var popup = document.getElementById('signup-popup');

        if (!popup) return;

        var closeButtons = popup.querySelectorAll(
            '.signup-popup-close, .signup-popup-skip'
        );

        if (!sessionStorage.getItem('signupPopupDismissed')) {
            setTimeout(function () {
                popup.hidden = false;
            }, 1200);
        }

        function closePopup() {
            popup.hidden = true;
            sessionStorage.setItem('signupPopupDismissed', '1');
        }

        closeButtons.forEach(function (button) {
            button.addEventListener('click', closePopup);
        });

        popup.addEventListener('click', function (e) {
            if (e.target === popup) {
                closePopup();
            }
        });
    })();

})();
(function () {
    var mode = location.pathname.split('/')[1];
    var modes = ['food','activities','eventful','events','punguza','students','recipes','thrift','december'];
    if (modes.indexOf(mode) === -1) return;
    var card = '.result-item, .chef-card, .rc-card, .th-grid > *';

    function send(data) {
        data.mode = mode;
        navigator.sendBeacon('/track/', JSON.stringify(data));
    }

    function start() {
        var amount = new URLSearchParams(location.search).get('amount') || 0;
        send({ kind: 'view', amount: amount, empty: !document.querySelector(card) });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
    else start();

    document.addEventListener('click', function (e) {
        var link = e.target.closest('a[href^="http"]');
        if (!link || link.host === location.host) return;
        var post = link.closest(card);
        if (!post) return;
        var el = post.querySelector('.result-name') || post.querySelector('.chef-name')
            || post.querySelector('h2, h3, strong');
        var name = el && Array.from(el.childNodes)
            .map(function (n) { return n.textContent.trim(); }).find(Boolean);
        var img = post.querySelector('img[alt]');
        send({ kind: 'out',
               label: name || (img && img.alt) || 'Unnamed post',
               link: link.textContent.trim() });
    }, true);
})();
(function () {
    var CARD = '.result-item, .chef-card, .rc-card, .th-grid > *, li';
    var done = new WeakSet();

    function id(card) {
        var btn = card.querySelector('.bm-btn[data-kind][data-pk]');
        return btn && [btn.dataset.kind, btn.dataset.pk];
    }
    function send(event, posts) {
        navigator.sendBeacon('/seen/', JSON.stringify({ event: event, posts: posts }));
    }
    function start() {
        var watch = new IntersectionObserver(function (entries) {
            var posts = [];
            entries.forEach(function (e) {
                if (!e.isIntersecting || done.has(e.target)) return;
                done.add(e.target);
                watch.unobserve(e.target);
                posts.push(id(e.target));
            });
            if (posts.length) send('view', posts);
        }, { threshold: 0.25 });
        document.querySelectorAll('.bm-btn[data-kind][data-pk]').forEach(function (btn) {
            var card = btn.closest(CARD);
            if (card) watch.observe(card);
        });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
    else start();

    document.addEventListener('click', function (e) {
        var link = e.target.closest('a[href]');
        if (!link || (link.host === location.host && link.pathname.indexOf('/out/') !== 0)) return;
        if (!/^https?:/.test(link.href)) return;
        var card = link.closest(CARD);
        if (card && id(card)) send('click', [id(card)]);
    }, true);
})();
