document.addEventListener("DOMContentLoaded", () => {
  // Dropdown toggle for mobile/click
  const dropdown = document.querySelector(".nav-dropdown");
  if (dropdown) {
    const trigger = dropdown.querySelector(".nav-dropdown-trigger");
    if (trigger) {
      trigger.addEventListener("click", (e) => {
        e.preventDefault();
        dropdown.classList.toggle("open");
      });
    }
    document.addEventListener("click", (e) => {
      if (!dropdown.contains(e.target)) {
        dropdown.classList.remove("open");
      }
    });
  }

  // Floating AI Assistant Drawer
  const chatToggle = document.getElementById("chatWidgetBtn");
  const chatDrawer = document.getElementById("chatDrawer");
  const chatClose = document.getElementById("chatCloseBtn");
  const chatForm = document.getElementById("floatingChatForm");
  const chatInput = document.getElementById("floatingChatInput");
  const chatMessages = document.getElementById("floatingChatMessages");

  if (chatToggle && chatDrawer) {
    chatToggle.addEventListener("click", () => chatDrawer.classList.toggle("open"));
  }
  if (chatClose && chatDrawer) {
    chatClose.addEventListener("click", () => chatDrawer.classList.remove("open"));
  }

  if (chatForm && chatInput && chatMessages) {
    chatForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = chatInput.value.trim();
      if (!text) return;

      appendBubble(chatMessages, text, "user");
      chatInput.value = "";

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, page_url: window.location.pathname }),
        });
        const data = await res.json();
        appendBubble(chatMessages, data.reply || "Sorry, I could not process that.", "bot");
      } catch {
        appendBubble(chatMessages, "Unable to reach AI Assistant right now.", "bot");
      }
    });
  }
});

function appendBubble(container, text, role) {
  const div = document.createElement("div");
  div.className = `chat-bubble ${role}`;
  div.textContent = text;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}
