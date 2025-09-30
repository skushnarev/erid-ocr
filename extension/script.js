setInterval(() => {
  document
    .querySelectorAll('.Message.message-list-item, [data-message-id]')
    .forEach(msg => {
      if (msg.classList.contains('is-ad-erid')) return;

      // Текст всего сообщения
      const text = (msg.innerText || msg.textContent || '').toLowerCase();

      // Проверка plain-text (включая "Erid:...")
      const hasEridInText = text.includes('erid');

      // Проверка href у ссылок внутри
      const hasEridInLink = Array.from(msg.querySelectorAll('a')).some(link => {
        const href = (link.getAttribute('href') || '').toLowerCase();
        // учтём также атрибуты типа tel:, https:, и т.д.
        return href.includes('erid');
      });

      if (hasEridInText || hasEridInLink) {
        msg.classList.add('is-ad-erid');
      }
    });
}, 500);