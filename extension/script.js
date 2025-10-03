const API_URL = "http://127.0.0.1:8000/ocr?gpu=true";
let ocrAvailable = false;
fetch(API_URL, { method: 'POST', body: new FormData() }).then(() => ocrAvailable = true).catch(() => ocrAvailable = false);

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

setInterval(async () => {
  const messages = document.querySelectorAll('.Message.message-list-item, [data-message-id]');

  for (const msg of messages) {
    if (msg.classList.contains('is-ad-erid') || msg.dataset.eridChecked) continue;
    msg.dataset.eridChecked = "1";

    const text = (msg.innerText || msg.textContent || '').toLowerCase();
    const hasEridInText = text.includes('erid');
    const hasEridInLink = Array.from(msg.querySelectorAll('a')).some(link =>
      (link.getAttribute('href') || '').toLowerCase().includes('erid')
    );

    if (hasEridInText || hasEridInLink) {
      msg.classList.add('is-ad-erid');
      continue;
    }

    if (!ocrAvailable) continue;

    const imgs = msg.querySelectorAll('img.full-media');

    if (imgs.length > 0) {
      try {
        const results = await Promise.all(
          Array.from(imgs).map(img => checkImageForErid(img))
        );

        if (results.some(result => result)) {
          msg.classList.add('is-ad-erid');
          continue;
        }
      } catch (e) {
        console.error("Error checking images:", e);
      }
    }
  }
}, 3000);