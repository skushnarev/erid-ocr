const API_URL = "http://127.0.0.1:8000/ocr?gpu=true";

async function checkImageForErid(img) {
  try {
    const blob = await fetch(img.src).then(r => r.blob());
    const formData = new FormData();
    formData.append("file", blob, "image.png");
    const resp = await fetch(API_URL, { method: "POST", body: formData });
    if (!resp.ok) return false;
    const data = await resp.json();
    return data.erid_f === true;
  } catch (e) {
    console.warn("OCR error:", e);
    console.log(img);
    return false;
  }
}

setInterval(() => {
  document.querySelectorAll('.Message.message-list-item, [data-message-id]').forEach(async msg => {
    if (msg.classList.contains('is-ad-erid') || msg.dataset.eridChecked) return;
    msg.dataset.eridChecked = "1"; // помечаем, что сообщение обработано

    const text = (msg.innerText || msg.textContent || '').toLowerCase();
    const hasEridInText = text.includes('erid');
    const hasEridInLink = Array.from(msg.querySelectorAll('a')).some(link =>
      (link.getAttribute('href') || '').toLowerCase().includes('erid')
    );

    if (hasEridInText || hasEridInLink) {
      msg.classList.add('is-ad-erid');
      return;
    }

    const img = msg.querySelector('.media-inner img[src]');
    if (img) {
      const found = await checkImageForErid(img);
      if (found) {
        msg.classList.add('is-ad-erid');
      }
    }
  });
}, 500);
