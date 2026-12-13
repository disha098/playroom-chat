const authView = document.querySelector("#auth-view");
const chatView = document.querySelector("#chat-view");
const authForm = document.querySelector("#auth-form");
const authFeedback = document.querySelector("#auth-feedback");
const authToggle = document.querySelector("#auth-toggle");
const authTitle = document.querySelector("#auth-title");
const authDescription = document.querySelector("#auth-description");
const authSubmit = document.querySelector("#auth-submit");
const passwordInput = document.querySelector("#password");
const userResults = document.querySelector("#user-results");
const userSearch = document.querySelector("#user-search");
const conversationList = document.querySelector("#conversation-list");
const messageList = document.querySelector("#message-list");
const messageForm = document.querySelector("#message-form");
const messageInput = document.querySelector("#message-input");
const gameDialog = document.querySelector("#game-dialog");

let isRegistering = false;
let currentUser = null;
let activeConversationId = null;
let searchTimer = null;
const displayedMessageIds = new Set();

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}

function showFeedback(element, message, isError = true) {
  element.textContent = message;
  element.classList.toggle("success", !isError && Boolean(message));
  element.classList.toggle("error", isError && Boolean(message));
}

function initials(username) {
  return username ? username.trim().charAt(0).toUpperCase() : "?";
}

function showAuth() {
  currentUser = null;
  authView.hidden = false;
  chatView.hidden = true;
  authForm.reset();
  showFeedback(authFeedback, "");
}

function showChat(user) {
  currentUser = user;
  authView.hidden = true;
  chatView.hidden = false;
  document.querySelector("#profile-name").textContent = user.username;
  document.querySelector("#profile-avatar").textContent = initials(user.username);
  userSearch.value = "";
  loadUsers("");
  loadConversations();
}

function setAuthMode(registering) {
  isRegistering = registering;
  authTitle.textContent = registering ? "Make yourself at home" : "Welcome back";
  authDescription.textContent = registering
    ? "Create an account and say hello to someone."
    : "Sign in and pick up where you left off.";
  authSubmit.textContent = registering ? "Create account" : "Sign in";
  document.querySelector("#auth-switch-label").textContent = registering ? "Already a member?" : "New here?";
  authToggle.textContent = registering ? "Sign in" : "Create an account";
  passwordInput.autocomplete = registering ? "new-password" : "current-password";
  showFeedback(authFeedback, "");
}

async function loadUsers(query) {
  try {
    const data = await api(`/api/users?q=${encodeURIComponent(query)}`);
    userResults.replaceChildren();
    if (!data.users.length) {
      const empty = document.createElement("p");
      empty.className = "list-hint";
      empty.textContent = query ? "No one found. Try another name." : "Search for a username to start a chat.";
      userResults.append(empty);
      return;
    }
    data.users.forEach((user) => {
      const row = document.createElement("div");
      row.className = "person-row";
      const avatar = document.createElement("span");
      avatar.className = "avatar small-avatar";
      avatar.textContent = initials(user.username);
      const name = document.createElement("span");
      name.className = "person-name";
      name.textContent = user.username;
      const start = document.createElement("button");
      start.type = "button";
      start.className = "person-add";
      start.textContent = "+";
      start.setAttribute("aria-label", `Start a conversation with ${user.username}`);
      start.addEventListener("click", () => startConversation(user));
      row.append(avatar, name, start);
      userResults.append(row);
    });
  } catch (error) {
    userResults.replaceChildren();
    const hint = document.createElement("p");
    hint.className = "list-hint error";
    hint.textContent = error.message;
    userResults.append(hint);
  }
}

async function loadConversations(selectId = activeConversationId) {
  try {
    const data = await api("/api/conversations");
    conversationList.replaceChildren();
    document.querySelector("#conversation-count").textContent = data.conversations.length;
    data.conversations.forEach((conversation) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = `conversation-item${conversation.id === selectId ? " selected" : ""}`;
      const avatar = document.createElement("span");
      avatar.className = "avatar small-avatar";
      avatar.textContent = initials(conversation.user.username);
      const details = document.createElement("span");
      details.className = "conversation-details";
      const name = document.createElement("span");
      name.className = "conversation-name";
      name.textContent = conversation.user.username;
      const preview = document.createElement("span");
      preview.className = "conversation-preview";
      const latest = conversation.latest_message;
      preview.textContent = latest
        ? (latest.message_type === "game" ? `Shared ${latest.game.name}` : latest.content)
        : "Say hello!";
      details.append(name, preview);
      button.append(avatar, details);
      button.addEventListener("click", () => openConversation(conversation));
      conversationList.append(button);
    });
    if (selectId) {
      const selected = data.conversations.find((conversation) => conversation.id === selectId);
      if (selected) openConversation(selected, false);
      else if (activeConversationId === selectId) closeConversation();
    }
  } catch (error) {
    conversationList.replaceChildren();
    const hint = document.createElement("p");
    hint.className = "list-hint error";
    hint.textContent = error.message;
    conversationList.append(hint);
  }
}

async function startConversation(user) {
  try {
    const data = await api("/api/conversations", {
      method: "POST",
      body: JSON.stringify({ user_id: user.id }),
    });
    await loadConversations(data.conversation.id);
  } catch (error) {
    window.alert(error.message);
  }
}

function openConversation(conversation, loadMessages = true) {
  if (conversation.id !== activeConversationId) {
    displayedMessageIds.clear();
    messageList.replaceChildren();
  }
  activeConversationId = conversation.id;
  document.querySelector("#empty-state").hidden = true;
  document.querySelector("#active-chat").hidden = false;
  document.querySelector("#chat-name").textContent = conversation.user.username;
  document.querySelector("#chat-avatar").textContent = initials(conversation.user.username);
  document.querySelectorAll(".conversation-item").forEach((item) => item.classList.remove("selected"));
  const selected = [...conversationList.children].find((item) =>
    item.querySelector(".conversation-name")?.textContent === conversation.user.username
  );
  selected?.classList.add("selected");
  if (loadMessages) loadMessagesForActiveConversation();
}

function closeConversation() {
  activeConversationId = null;
  document.querySelector("#active-chat").hidden = true;
  document.querySelector("#empty-state").hidden = false;
}

function renderMessage(message) {
  const own = message.sender_id === currentUser.id;
  const article = document.createElement("article");
  article.className = `message${own ? " own-message" : ""}`;
  const author = document.createElement("span");
  author.className = "message-author";
  author.textContent = own ? "You" : message.sender_username;
  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  if (message.message_type === "game" && message.game) {
    const game = document.createElement("div");
    game.className = "shared-game";
    const icon = document.createElement("span");
    icon.className = "game-icon";
    icon.textContent = "♧";
    const details = document.createElement("span");
    const title = document.createElement("strong");
    title.textContent = message.game.name;
    details.append(title);
    if (message.game.description) {
      const description = document.createElement("span");
      description.className = "game-description";
      description.textContent = message.game.description;
      details.append(description);
    }
    game.append(icon, details);
    bubble.append(game);
    if (message.content) {
      const note = document.createElement("p");
      note.className = "game-note";
      note.textContent = message.content;
      bubble.append(note);
    }
  } else {
    bubble.textContent = message.content;
  }
  const time = document.createElement("time");
  time.className = "message-time";
  if (message.created_at) {
    const date = new Date(message.created_at);
    time.dateTime = date.toISOString();
    time.textContent = date.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  }
  article.append(author, bubble, time);
  messageList.append(article);
}

async function loadMessagesForActiveConversation() {
  const conversationId = activeConversationId;
  if (!conversationId) return;
  try {
    const data = await api(`/api/conversations/${conversationId}/messages`);
    if (conversationId !== activeConversationId) return;
    if (!data.messages.length && displayedMessageIds.size === 0) {
      const hint = document.createElement("p");
      hint.className = "message-hint";
      hint.textContent = "This is the beginning of something good.";
      messageList.append(hint);
    }
    const shouldScroll = messageList.scrollHeight - messageList.scrollTop - messageList.clientHeight < 80;
    data.messages.forEach((message) => {
      if (!displayedMessageIds.has(message.id)) {
        messageList.querySelector(".message-hint")?.remove();
        renderMessage(message);
        displayedMessageIds.add(message.id);
      }
    });
    if (shouldScroll) messageList.scrollTop = messageList.scrollHeight;
  } catch (error) {
    window.alert(error.message);
  }
}

async function sendMessage(event) {
  event.preventDefault();
  const content = messageInput.value.trim();
  if (!content || !activeConversationId) return;
  try {
    const data = await api(`/api/conversations/${activeConversationId}/messages`, {
      method: "POST",
      body: JSON.stringify({ message_type: "text", content }),
    });
    messageInput.value = "";
    messageList.querySelector(".message-hint")?.remove();
    renderMessage(data.message);
    displayedMessageIds.add(data.message.id);
    messageList.scrollTop = messageList.scrollHeight;
    loadConversations(activeConversationId);
  } catch (error) {
    window.alert(error.message);
  }
}

async function openGamePicker() {
  const gameList = document.querySelector("#game-list");
  const feedback = document.querySelector("#game-feedback");
  gameList.replaceChildren();
  showFeedback(feedback, "");
  try {
    const data = await api("/api/games");
    if (!data.games.length) {
      showFeedback(feedback, "No games are available yet. Run the game seeder to add some.", false);
    }
    data.games.forEach((game) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "game-option";
      const title = document.createElement("strong");
      title.textContent = game.name;
      const description = document.createElement("span");
      description.textContent = game.description || "A game worth sharing.";
      button.append(title, description);
      button.addEventListener("click", () => shareGame(game.id));
      gameList.append(button);
    });
    gameDialog.showModal();
  } catch (error) {
    showFeedback(feedback, error.message);
    gameDialog.showModal();
  }
}

async function shareGame(gameId) {
  try {
    const data = await api(`/api/conversations/${activeConversationId}/messages`, {
      method: "POST",
      body: JSON.stringify({ message_type: "game", game_id: gameId }),
    });
    gameDialog.close();
    messageList.querySelector(".message-hint")?.remove();
    renderMessage(data.message);
    displayedMessageIds.add(data.message.id);
    messageList.scrollTop = messageList.scrollHeight;
    loadConversations(activeConversationId);
  } catch (error) {
    showFeedback(document.querySelector("#game-feedback"), error.message);
  }
}

authToggle.addEventListener("click", () => setAuthMode(!isRegistering));
authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  showFeedback(authFeedback, "");
  const formData = new FormData(authForm);
  try {
    const endpoint = isRegistering ? "/api/register" : "/api/login";
    const data = await api(endpoint, {
      method: "POST",
      body: JSON.stringify({
        username: formData.get("username"),
        password: formData.get("password"),
      }),
    });
    showChat(data.user);
  } catch (error) {
    showFeedback(authFeedback, error.message);
  }
});

document.querySelector("#logout-button").addEventListener("click", async () => {
  try {
    await api("/api/logout", { method: "POST" });
    closeConversation();
    showAuth();
  } catch (error) {
    window.alert(error.message);
  }
});

userSearch.addEventListener("input", () => {
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(() => loadUsers(userSearch.value.trim()), 180);
});
messageForm.addEventListener("submit", sendMessage);
messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    messageForm.requestSubmit();
  }
});
document.querySelector("#game-button").addEventListener("click", openGamePicker);
gameDialog.addEventListener("click", (event) => {
  if (event.target === gameDialog) gameDialog.close();
});

api("/api/me")
  .then((data) => (data.user ? showChat(data.user) : showAuth()))
  .catch(() => showAuth());

window.setInterval(() => {
  if (document.hidden || !currentUser || !activeConversationId) return;
  loadMessagesForActiveConversation();
  loadConversations(activeConversationId);
}, 4000);
