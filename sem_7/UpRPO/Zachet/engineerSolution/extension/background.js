chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "process_question") {
    const isImage = message.is_image || false; // По умолчанию false
    console.log("Получен вопрос от content.js:", message.question);
    console.log("Флаг is_image:", isImage);

    fetch("http://localhost:5000/get_answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: message.question, is_image: isImage }) // Передаем флаг на сервер
    })
      .then(response => response.json())
      .then(data => {
        console.log("Ответ от сервера:", data);
        sendResponse({ answer: data.answer });
      })
      .catch(error => {
        console.error("Ошибка при запросе:", error);
        sendResponse({ error: "Ошибка при запросе" });
      });

    return true; // Позволяет использовать sendResponse асинхронно
  }
});
