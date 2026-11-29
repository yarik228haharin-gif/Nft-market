(() => {
  const tg = window.Telegram?.WebApp;
  tg?.ready();
  tg?.expand();

  const API_URL = "https://nft-market-594m.onrender.com/api/offer";

  let currency = "Stars";
  let display = "GIF";
  const $ = (id) => document.getElementById(id);

  function setupSegmented(id, setter) {
    const root = $(id);
    root.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-value]");
      if (!button) return;
      root.querySelectorAll(".option").forEach((item) =>
        item.classList.remove("selected")
      );
      button.classList.add("selected");
      setter(button.dataset.value);
    });
  }

  setupSegmented("currency-options", (value) => currency = value);
  setupSegmented("display-options", (value) => display = value);

  function updateRemoveButtons() {
    const rows = [...document.querySelectorAll(".nft-row")];
    rows.forEach((row) => {
      row.querySelector(".remove").hidden = rows.length === 1;
    });
  }

  $("add-nft").addEventListener("click", () => {
    const row = document.createElement("div");
    row.className = "nft-row";

    const input = document.createElement("input");
    input.className = "nft-url";
    input.type = "url";
    input.placeholder = "https://t.me/nft/...";

    const remove = document.createElement("button");
    remove.className = "remove";
    remove.type = "button";
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Удалить NFT");

    remove.addEventListener("click", () => {
      row.remove();
      updateRemoveButtons();
    });

    row.append(input, remove);
    $("nft-list").append(row);
    updateRemoveButtons();
    input.focus();
  });

  $("generate").addEventListener("click", async () => {
    const amount = Number($("amount").value);
    const urls = [...document.querySelectorAll(".nft-url")]
      .map((input) => input.value.trim());

    if (!Number.isSafeInteger(amount) || amount <= 0) {
      alert("Введите целую сумму больше нуля.");
      $("amount").focus();
      return;
    }

    if (urls.some((url) => !url)) {
      alert("Заполните все поля NFT-ссылок.");
      return;
    }

    const valid = urls.every((url) => {
      try {
        const parsed = new URL(url);
        return parsed.protocol === "https:" &&
          parsed.hostname === "t.me" &&
          /^\/(nft|gift)\//i.test(parsed.pathname);
      } catch {
        return false;
      }
    });

    if (!valid) {
      alert("Проверьте ссылки NFT.");
      return;
    }

    if (!tg?.initData) {
      alert("Откройте приложение через Telegram.");
      return;
    }

    const payload = {
      amount,
      currency,
      language: $("language").value,
      display,
      nfts: urls
    };

    const button = $("generate");
    button.disabled = true;
    button.textContent = "Отправка...";

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          initData: tg.initData,
          offer: payload
        })
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Ошибка отправки заявки");
      }

      $("output").textContent = JSON.stringify(payload, null, 2);
      $("result").hidden = false;
      $("copy-status").textContent = "Заявка отправлена боту!";
      $("result").scrollIntoView({
        behavior: "smooth",
        block: "nearest"
      });

      alert("Заявка успешно отправлена!");

    } catch (error) {
      alert("Не удалось отправить заявку: " + error.message);
    } finally {
      button.disabled = false;
      button.textContent = "Generate offer";
    }
  });

  $("copy").addEventListener("click", async () => {
    const text = $("output").textContent;

    try {
      await navigator.clipboard.writeText(text);
      $("copy-status").textContent = "Данные скопированы.";
    } catch {
      const range = document.createRange();
      range.selectNodeContents($("output"));
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      $("copy-status").textContent =
        "Выделите текст и скопируйте его вручную.";
    }
  });

  updateRemoveButtons();
})();
