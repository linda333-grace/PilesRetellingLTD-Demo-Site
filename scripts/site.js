/**
 * PILES Retelling — shared site behaviour.
 * Navigation, scroll reveals, and the project enquiry form.
 * The form is deliberately honest: it prepares a brief, then the visitor
 * sends it through their own email app or WhatsApp. Nothing is discarded.
 */
(function () {
  'use strict';

  // Reveal styles only apply when this script has run, so content is never
  // hidden for visitors with JavaScript disabled.
  document.documentElement.classList.add('js');

  document.addEventListener('DOMContentLoaded', function () {
    initHeader();
    initMobileNav();
    initReveals();
    initYear();
    initEnquiryForm();
    initScrollProgress();
    initHeroTilt();
  });

  function initHeader() {
    var header = document.querySelector('.site-header');
    if (!header) return;
    var update = function () {
      header.classList.toggle('is-scrolled', window.scrollY > 8);
    };
    window.addEventListener('scroll', update, { passive: true });
    update();
  }

  function initMobileNav() {
    var toggle = document.getElementById('navToggle');
    var nav = document.getElementById('primaryNav');
    if (!toggle || !nav) return;

    var close = function () {
      document.body.classList.remove('nav-open');
      toggle.setAttribute('aria-expanded', 'false');
    };

    toggle.addEventListener('click', function () {
      var open = document.body.classList.toggle('nav-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });

    nav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', close);
    });

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && document.body.classList.contains('nav-open')) {
        close();
        toggle.focus();
      }
    });

    window.addEventListener('resize', function () {
      if (window.innerWidth > 930) close();
    });
  }

  function initReveals() {
    var items = document.querySelectorAll('.reveal');
    if (!items.length) return;

    if (!('IntersectionObserver' in window) ||
        window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      items.forEach(function (item) { item.classList.add('is-visible'); });
      return;
    }

    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0, rootMargin: '0px 0px -40px 0px' });

    items.forEach(function (item) {
      // Stagger items that sit side by side so groups arrive as a wave.
      var siblings = Array.prototype.filter.call(item.parentNode.children, function (el) {
        return el.classList.contains('reveal');
      });
      var index = siblings.indexOf(item);
      if (index > 0) item.style.transitionDelay = (Math.min(index, 5) * 0.06) + 's';
      observer.observe(item);
    });
  }

  function initScrollProgress() {
    var bar = document.createElement('div');
    bar.className = 'scroll-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);

    var update = function () {
      var scrollable = document.documentElement.scrollHeight - window.innerHeight;
      var progress = scrollable > 0 ? Math.min(1, window.scrollY / scrollable) : 0;
      bar.style.transform = 'scaleX(' + progress + ')';
    };
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    update();
  }

  function initHeroTilt() {
    var hero = document.querySelector('.hero');
    var panel = document.querySelector('.hero-panel');
    var stage = document.querySelector('.hero-stage');
    if (!hero || !panel) return;

    var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!finePointer || reduceMotion) return;

    var frame = null;
    var targetX = 0;
    var targetY = 0;
    var currentX = 0;
    var currentY = 0;

    var tick = function () {
      currentX += (targetX - currentX) * 0.12;
      currentY += (targetY - currentY) * 0.12;
      panel.style.transform = 'perspective(1200px) rotateY(' + currentX.toFixed(2) +
        'deg) rotateX(' + currentY.toFixed(2) + 'deg)';
      if (stage) {
        stage.style.setProperty('--px', (currentX / 3).toFixed(3));
        stage.style.setProperty('--py', (currentY / -2.4).toFixed(3));
      }
      if (Math.abs(targetX - currentX) > 0.01 || Math.abs(targetY - currentY) > 0.01) {
        frame = requestAnimationFrame(tick);
      } else {
        frame = null;
        panel.style.transform = '';
      }
    };

    var start = function () {
      if (!frame) frame = requestAnimationFrame(tick);
    };

    hero.addEventListener('pointermove', function (event) {
      var rect = hero.getBoundingClientRect();
      targetX = ((event.clientX - rect.left) / rect.width - 0.5) * 3;
      targetY = ((event.clientY - rect.top) / rect.height - 0.5) * -2.4;
      start();
    });

    hero.addEventListener('pointerleave', function () {
      targetX = 0;
      targetY = 0;
      start();
    });
  }

  function initYear() {
    document.querySelectorAll('[data-year]').forEach(function (el) {
      el.textContent = String(new Date().getFullYear());
    });
  }

  var SERVICE_LABELS = {
    software: 'Website, app or software',
    systems: 'Business system',
    transformation: 'Workflow improvement',
    branding: 'Brand or online presence',
    ventures: 'Product development',
    training: 'Team training',
    other: 'Not sure yet / another service'
  };

  function initEnquiryForm() {
    var form = document.getElementById('enquiryForm');
    if (!form) return;

    var result = document.getElementById('formResult');
    var serviceSelect = document.getElementById('service');
    var status = document.getElementById('formStatus');
    var preview = document.getElementById('briefPreview');
    var emailLink = document.getElementById('emailLink');
    var whatsappLink = document.getElementById('whatsappLink');
    var editButton = document.getElementById('editBrief');
    var copyButton = document.getElementById('copyBrief');
    var copyNote = document.getElementById('copyNote');
    var briefText = '';

    // Preselect a service from a link such as contact.html?service=systems
    try {
      var params = new URLSearchParams(window.location.search);
      var requested = params.get('service');
      if (requested && serviceSelect && SERVICE_LABELS[requested]) {
        serviceSelect.value = requested;
      }
    } catch (error) {
      /* Older browsers simply keep the default. */
    }

    var fields = {
      name: document.getElementById('name'),
      organisation: document.getElementById('organisation'),
      email: document.getElementById('email'),
      phone: document.getElementById('phone'),
      service: serviceSelect,
      description: document.getElementById('description'),
      budget: document.getElementById('budget')
    };

    function setError(field, message) {
      var errorEl = document.getElementById(field.id + 'Error');
      if (message) {
        field.setAttribute('aria-invalid', 'true');
        if (errorEl) errorEl.textContent = message;
      } else {
        field.removeAttribute('aria-invalid');
        if (errorEl) errorEl.textContent = '';
      }
    }

    function validate() {
      var valid = true;
      var firstInvalid = null;

      if (!fields.name.value.trim() || fields.name.value.trim().length < 2) {
        setError(fields.name, 'Please enter your name.');
        valid = false;
        firstInvalid = firstInvalid || fields.name;
      } else {
        setError(fields.name, '');
      }

      var email = fields.email.value.trim();
      if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
        setError(fields.email, 'Please enter a valid email address.');
        valid = false;
        firstInvalid = firstInvalid || fields.email;
      } else {
        setError(fields.email, '');
      }

      var phone = fields.phone.value.trim();
      if (phone && phone.replace(/\D/g, '').length < 7) {
        setError(fields.phone, 'Please add a phone or WhatsApp number.');
        valid = false;
        firstInvalid = firstInvalid || fields.phone;
      } else {
        setError(fields.phone, '');
      }

      if (!fields.service.value) {
        setError(fields.service, 'Please choose the service you need.');
        valid = false;
        firstInvalid = firstInvalid || fields.service;
      } else {
        setError(fields.service, '');
      }

      if (!fields.description.value.trim() || fields.description.value.trim().length < 10) {
        setError(fields.description, 'Please describe the problem in at least one sentence.');
        valid = false;
        firstInvalid = firstInvalid || fields.description;
      } else {
        setError(fields.description, '');
      }

      if (status) status.textContent = valid ? '' : 'Please check the highlighted fields and try again.';
      if (firstInvalid) firstInvalid.focus();
      return valid;
    }

    Object.keys(fields).forEach(function (key) {
      var field = fields[key];
      if (!field) return;
      field.addEventListener('input', function () {
        if (field.getAttribute('aria-invalid') === 'true') setError(field, '');
      });
      field.addEventListener('change', function () {
        if (field.getAttribute('aria-invalid') === 'true') setError(field, '');
      });
    });

    form.addEventListener('submit', function (event) {
      event.preventDefault();
      if (!validate()) return;

      var name = fields.name.value.trim();
      var organisation = fields.organisation.value.trim();
      var email = fields.email.value.trim();
      var phone = fields.phone.value.trim();
      var service = SERVICE_LABELS[fields.service.value] || fields.service.value;
      var budget = fields.budget.value.trim();
      var description = fields.description.value.trim();

      briefText =
        'New project enquiry — PILES Retelling\n\n' +
        'Name: ' + name + '\n' +
        (organisation ? 'Business / organisation: ' + organisation + '\n' : '') +
        'Email: ' + email + '\n' +
        (phone ? 'Phone / WhatsApp: ' + phone + '\n' : '') +
        'Service needed: ' + service + '\n' +
        (budget ? 'Estimated budget: ' + budget + '\n' : '') +
        '\nWhat we need help with:\n' + description + '\n';

      var subject = 'Project enquiry — ' + (organisation || name);
      var emailUrl = 'mailto:info@pilesretelling.com?subject=' + encodeURIComponent(subject) +
        '&body=' + encodeURIComponent(briefText);
      var whatsappUrl = 'https://wa.me/256791985506?text=' + encodeURIComponent(briefText);

      if (preview) preview.textContent = briefText;
      if (emailLink) emailLink.href = emailUrl;
      if (whatsappLink) whatsappLink.href = whatsappUrl;
      if (copyNote) copyNote.textContent = '';

      form.hidden = true;
      if (result) {
        result.classList.add('is-visible');
        result.setAttribute('tabindex', '-1');
        result.focus();
      }
    });

    if (editButton) {
      editButton.addEventListener('click', function () {
        if (result) {
          result.classList.remove('is-visible');
          result.removeAttribute('tabindex');
        }
        form.hidden = false;
        fields.name.focus();
      });
    }

    if (copyButton) {
      copyButton.addEventListener('click', function () {
        var done = function () {
          var original = copyButton.textContent;
          copyButton.textContent = 'Brief copied';
          if (copyNote) copyNote.textContent = 'Paste it into an email or WhatsApp message.';
          window.setTimeout(function () {
            copyButton.textContent = original;
          }, 2200);
        };

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(briefText).then(done).catch(function () {
            selectPreview();
          });
        } else {
          selectPreview();
        }

        function selectPreview() {
          if (!preview) return;
          var range = document.createRange();
          range.selectNodeContents(preview);
          var selection = window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
          if (copyNote) copyNote.textContent = 'Your browser blocked automatic copying. The brief is selected — press Ctrl+C or ⌘+C.';
        }
      });
    }
  }
})();
