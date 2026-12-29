if (!document.getElementById("toast-notification")) {
  const notificationContainer = document.createElement("div");
  notificationContainer.id = "toast-notification";
  notificationContainer.style.cssText = `
    position: fixed;
    bottom: 10px;
    right: 10px;
    background: rgba(255, 255, 255, 0.8);
    color: black;
    padding: 10px;
    border-radius: 5px;
    font-size: 14px;
    z-index: 1000;
    opacity: 0;
    transition: opacity 0.3s ease-in-out;
  `;
  document.body.appendChild(notificationContainer);
}

function showNotification(message) {
  const notification = document.getElementById("toast-notification");
  notification.textContent = message;
  notification.style.opacity = "1";

  setTimeout(() => {
    notification.style.opacity = "0";
  }, 1000); 
}

function closeNotification() {
  const notification = document.getElementById("toast-notification");
  notification.style.opacity = "0";
}

document.addEventListener("click", event => {
  if (!event.shiftKey) return;

  const target = event.target;
  if (target && target.innerText) {
    const question = target.innerText;
    if (question) {
      console.log("Текст для обработки:", question);
      chrome.runtime.sendMessage(
        { action: "process_question", question: question },
        response => {
          if (response && response.answer) {
            showNotification("Ответ: " + response.answer);
          } else if (response && response.error) {
            console.error(response.error);
            showNotification("Ошибка: " + response.error);
          } else {
            showNotification("Неизвестная ошибка");
          }
        }
      );
    }
  }
});


document.addEventListener("keydown", event => {
  console.log(event.key)
  if (event.key === "q" || event.key === "Q" || event.key === "й" || event.key === "Й") {
    closeNotification();
  }
});

let shiftPressed = false;


document.addEventListener("keydown", event => {
  if (event.key === "Shift") {
    shiftPressed = true; 
    console.log("Shift зажат");
  }

  if (shiftPressed && (event.key.toLowerCase() === "z" || event.key.toLowerCase() === "я")) {
    console.log("Обнаружено нажатие Shift + Z");

    navigator.clipboard.readText()
  .then(text => {
    console.log("Текст из буфера обмена:", text);

    if (text) {
      const trimmedText = text.trim();
      console.log("Текст из буфера обмена (trimmedText):", trimmedText);

      chrome.runtime.sendMessage(
        { action: "process_question", question: trimmedText, is_image: true },
        response => {
          console.log("Ответ от background:", response);
    
          if (response && response.answer) {
            showNotification("Ответ: " + response.answer);
          } else if (response && response.error) {
            console.error("Ошибка от background:", response.error);
            showNotification("Ошибка: " + response.error);
          } else {
            console.error("Неизвестная ошибка в ответе");
            showNotification("Неизвестная ошибка");
          }
        }
      );
    } else {
      console.warn("Буфер обмена пуст");
      showNotification("Буфер обмена пуст.");
    }
  })

      .catch(err => {
        console.error("Ошибка при чтении буфера обмена:", err);
        showNotification("Ошибка при чтении буфера обмена.");
      });
  }
});


document.addEventListener("keyup", event => {
  if (event.key === "Shift") {
    shiftPressed = false;
    console.log("Shift отпущен");
  }
});
