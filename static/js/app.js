(() => {
  const $ = (id) => document.getElementById(id);
  const messagesEl = $("messages");
  const input = $("messageInput");
  const sendBtn = $("sendBtn");
  const clearBtn = $("clearBtn");
  const micBtn = $("micBtn");
  const voiceStatus = $("voiceStatus");
  const charCount = $("charCount");
  const languageSelect = $("languageSelect");
  const inputLanguageSelect = $("inputLanguageSelect");
  const speakToggle = $("speakToggle");

  let history = [];
  let conversationId = localStorage.getItem("polylingoConversationId") || `pl-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  localStorage.setItem("polylingoConversationId", conversationId);

  const STORAGE_KEY = "polylingoConversations";
  const ACTIVE_KEY = "polylingoConversationId";
  function readConversations() {
    try {
      const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      return Array.isArray(value) ? value : [];
    } catch (_) { return []; }
  }
  let conversations = readConversations();
  function saveConversations() {
    try {
      conversations.sort((a,b) => (b.updatedAt || 0) - (a.updatedAt || 0));
      localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations.slice(0,100)));
      localStorage.setItem(ACTIVE_KEY, conversationId);
    } catch (error) { console.warn("Could not save browser chat history:", error); }
  }
  function currentConversation() {
    let item = conversations.find(c => c.id === conversationId);
    if (!item) {
      item = {id:conversationId, title:"New conversation", updatedAt:Date.now(), messages:[]};
      conversations.unshift(item);
    }
    return item;
  }
  function persistConversation() {
    const item = currentConversation();
    item.messages = history.map(m => ({role:m.role, content:m.content}));
    const first = item.messages.find(m => m.role === "user");
    item.title = first ? first.content.slice(0,42) + (first.content.length > 42 ? "…" : "") : "New conversation";
    item.updatedAt = Date.now();
    saveConversations();
    renderChatHistory();
  }
  function renderWelcome() {
    messagesEl.innerHTML = `<div class="welcome" id="welcome">

                        <div class="welcome-icon">✦</div>

                        <h3>Hey there! ఎలా ఉన్నావు?</h3>

                        <p>
                            Send a message in your language.
                            I’ll try to understand what you need.
                        </p>


                        <div class="prompt-grid">

                            <button class="prompt" data-message="Hi PolyLingo!">
                                <span>👋</span>
                                <b>Say hello</b>
                                <small>Start a conversation</small>
                            </button>

                            <button class="prompt" data-message="Naku tomorrow exam undi, make a study plan">
                                <span>📚</span>
                                <b>Study plan</b>
                                <small>Try code-mixed input</small>
                            </button>

                            <button class="prompt" data-message="Give me tips for time management">
                                <span>⏳</span>
                                <b>Manage time</b>
                                <small>Build better habits</small>
                            </button>

                            <button class="prompt" data-message="I need some motivation">
                                <span>🌱</span>
                                <b>Get motivated</b>
                                <small>A little encouragement</small>
                            </button>

                        </div>

                    </div>`;
    bindPromptButtons(messagesEl);
  }
  function renderConversation(id) {
    const item = conversations.find(c => c.id === id);
    if (!item) return;
    stopSpeech();
    conversationId = id;
    localStorage.setItem(ACTIVE_KEY, id);
    history = (item.messages || []).map(m => ({role:m.role, content:m.content}));
    messagesEl.innerHTML = "";
    if (!history.length) renderWelcome();
    else history.forEach(m => addMessage(m.role, m.content));
    renderChatHistory();
    voiceStatus.textContent = "Conversation restored.";
  }
  function renderChatHistory() {
    const list = $("chatHistoryList");
    if (!list) return;
    list.innerHTML = "";
    const sorted = [...conversations].sort((a,b) => (b.updatedAt || 0) - (a.updatedAt || 0));
    if (!sorted.length) {
      const empty = document.createElement("div");
      empty.className = "history-empty";
      empty.textContent = "Your chats will appear here";
      list.appendChild(empty);
      return;
    }
    sorted.forEach(item => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "history-item" + (item.id === conversationId ? " active" : "");
      button.title = item.title || "New conversation";
      const title = document.createElement("span");
      title.className = "history-item-title";
      title.textContent = item.title || "New conversation";
      button.appendChild(title);
      button.addEventListener("click", () => renderConversation(item.id));
      list.appendChild(button);
    });
  }
  function startNewConversation() {
    history = [];
    conversationId = `pl-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    currentConversation();
    saveConversations();
    stopSpeech();
    renderWelcome();
    setText("detectedLanguage","—");
    setText("languageConfidence","Waiting for your message");
    setText("predictedIntent","—");
    setText("intentConfidence","General AI model");
    setText("responseLanguage",languageLabels[languageSelect.value] || "Auto-detect");
    voiceStatus.textContent = "New conversation started.";
    renderChatHistory();
  }
  let isSending = false;
  let mediaRecorder = null;
  let recordedChunks = [];
  let isRecording = false;
  let currentAudio = null;
  let speechGeneration = 0;

  const languageLabels = {auto:"Auto-detect", en:"English", hi:"Hindi", te:"Telugu", gu:"Gujarati"};
  const speechLocales = {en:"en-US", hi:"hi-IN", te:"te-IN", gu:"gu-IN"};

  function setText(id, value) {
    const el = $(id);
    if (el) el.textContent = value;
  }

  function addMessage(role, text, isError = false) {
    const welcome = $("welcome");
    if (welcome) welcome.remove();
    const node = document.createElement("div");
    node.className = `message ${role}${isError ? " error" : ""}`;
    node.textContent = text;
    messagesEl.appendChild(node);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return node;
  }

  function detectLanguage(text) {
    if (/[\u0C00-\u0C7F]/.test(text)) return "Telugu";
    if (/[\u0A80-\u0AFF]/.test(text)) return "Gujarati";
    if (/[\u0900-\u097F]/.test(text)) return "Hindi";
    if (/\b(naku|undhi|ledu|ela|bagunnava|cheppu|meeru)\b/i.test(text)) return "Telugu / code-mixed";
    if (/\b(hai|kaise|mujhe|kya|nahi|acha)\b/i.test(text)) return "Hindi / code-mixed";
    return "English / mixed";
  }

  function detectIntent(text) {
    const t = text.toLowerCase();
    if (/translate|meaning|in hindi|in telugu|in gujarati/.test(t)) return "Translation";
    if (/study|exam|homework|learn/.test(t)) return "Study assistance";
    if (/code|python|javascript|error|debug/.test(t)) return "Programming";
    if (/plan|schedule|routine/.test(t)) return "Planning";
    if (/motivat|sad|stress|feel/.test(t)) return "Support";
    if (/\?$/.test(t) || /^(what|why|how|when|where|who)\b/.test(t)) return "Question answering";
    return "General conversation";
  }

  function updateInsights(text, responseLang) {
    setText("detectedLanguage", detectLanguage(text));
    setText("languageConfidence", "Heuristic estimate · not a trained classifier");
    setText("predictedIntent", detectIntent(text));
    setText("intentConfidence", "Estimated from message keywords");
    setText("responseLanguage", languageLabels[responseLang] || "Auto-detect");
  }

  function inferReplyLanguage(text) {
    if (/[\u0C00-\u0C7F]/.test(text)) return "te";
    if (/[\u0A80-\u0AFF]/.test(text)) return "gu";
    if (/[\u0900-\u097F]/.test(text)) return "hi";
    return "en";
  }

  function stopSpeech() {
    speechGeneration += 1;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    if (currentAudio) {
      currentAudio.pause();
      try { currentAudio.currentTime = 0; } catch (_) {}
      currentAudio = null;
    }
    audioQueue = [];
    // Do not reset audioBusy here: the in-flight queue runner must unwind first.
  }

  // Use server-side gTTS for the selected language. Browser voices often lack Telugu
  // and Gujarati, which caused those replies to be pronounced with an English voice.
  let audioQueue = [];
  let audioBusy = false;
  let lastTtsError = "";

  async function queueSpeech(text, chosenLanguage, generation) {
    if (!speakToggle.checked || !text.trim() || generation !== speechGeneration) return;
    const lang = chosenLanguage === "auto" ? inferReplyLanguage(text) : chosenLanguage;
    lastTtsError = "";
    audioQueue.push({text: text.trim(), lang, generation});
    processAudioQueue();
  }

  async function processAudioQueue() {
    if (audioBusy) return;
    audioBusy = true;
    while (audioQueue.length) {
      const item = audioQueue.shift();
      if (item.generation !== speechGeneration || !speakToggle.checked) continue;
      try {
        voiceStatus.textContent = `Preparing ${languageLabels[item.lang] || "selected-language"} audio…`;
        const response = await fetch("/api/tts", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({text: item.text, language: item.lang})
        });
        if (!response.ok) {
          const data = await response.json().catch(() => ({}));
          throw new Error(data.error || "Multilingual audio could not be generated.");
        }
        const blob = await response.blob();
        if (item.generation !== speechGeneration || !speakToggle.checked) continue;
        const audioUrl = URL.createObjectURL(blob);
        await new Promise((resolve, reject) => {
          const audio = new Audio(audioUrl);
          currentAudio = audio;
          audio.onended = resolve;
          audio.onpause = () => resolve();
          audio.onerror = () => reject(new Error("Audio playback failed."));
          audio.play().catch(reject);
        }).finally(() => {
          if (currentAudio) currentAudio = null;
          URL.revokeObjectURL(audioUrl);
        });
      } catch (error) {
        if (item.generation === speechGeneration) {
          // Only use browser fallback for English. It may silently pronounce Indic
          // scripts incorrectly if the OS does not have the corresponding voice.
          if (item.lang === "en" && "speechSynthesis" in window) {
            const utterance = new SpeechSynthesisUtterance(item.text);
            utterance.lang = "en-US";
            window.speechSynthesis.speak(utterance);
          } else {
            lastTtsError = `Could not generate ${languageLabels[item.lang] || "selected-language"} speech. Check internet access and try again.`;
            voiceStatus.textContent = lastTtsError;
          }
        }
      }
    }
    audioBusy = false;
    if (lastTtsError) voiceStatus.textContent = lastTtsError;
    else if (speakToggle.checked) voiceStatus.textContent = "Reading reply in the selected language.";
  }

  function speakChunk(text, chosenLanguage, generation) {
    queueSpeech(text, chosenLanguage, generation);
  }

  function takeSpeakableText(buffer, force = false) {
    const text = buffer || "";
    // Prefer a sentence boundary, but never wait for punctuation indefinitely.
    const sentence = text.match(/^([\s\S]*?[.!?।॥؟]+(?:["'”’)\]]*)\s+)/);
    if (sentence) return {chunk: sentence[1].trim(), rest: text.slice(sentence[0].length)};

    // Stream a first phrase once it reaches a modest size. This is the key latency
    // fix: long answers without punctuation must not wait until the response ends.
    if (text.length >= 55) {
      const limit = Math.min(text.length, 100);
      let splitAt = text.lastIndexOf(" ", limit);
      if (splitAt < 35) splitAt = text.indexOf(" ", 45);
      if (splitAt > 0) return {chunk: text.slice(0, splitAt).trim(), rest: text.slice(splitAt + 1)};
    }
    if (force && text.trim()) return {chunk: text.trim(), rest: ""};
    return null;
  }

  function resolveResponseLanguage(text) {
    // Explicit response selector always wins.
    if (languageSelect.value !== "auto") return languageSelect.value;

    // Native scripts are the strongest signal.
    if (/[\u0C00-\u0C7F]/.test(text)) return "te";
    if (/[\u0A80-\u0AFF]/.test(text)) return "gu";
    if (/[\u0900-\u097F]/.test(text)) return "hi";

    // Common Romanized forms (e.g. "mera naam kya hai", "na peru cheppu").
    const t = text.toLowerCase();
    const teluguWords = /\b(na peru|naa peru|naku|naaku|cheppu|chepu|ela unn|bagunn|undhi|ledu|emiti|enti|meeru|neeku|telugu lo)\b/i;
    const hindiWords = /\b(mera|meri|mujhe|mujhko|tumhara|tumhara|aapka|kaise|kaisa|kya|kyun|kyu|hai|hain|nahi|nahin|batao|bolo|hindi mein|hindi me|naam kya)\b/i;
    const gujaratiWords = /\b(tamaru|tamaaru|maru naam|kem cho|majama|chhe|shu|gujarati ma|gujarati mein)\b/i;
    if (teluguWords.test(t)) return "te";
    if (gujaratiWords.test(t)) return "gu";
    if (hindiWords.test(t)) return "hi";

    // The dropdown next to the microphone doubles as the fallback language
    // when the response selector is Auto-detect. This avoids a confusing UI.
    if (inputLanguageSelect && inputLanguageSelect.value !== "en") return inputLanguageSelect.value;
    return "auto";
  }

  async function sendMessage(text = input.value) {
    text = (text || "").trim();
    if (!text || isSending) return;

    isSending = true;
    sendBtn.disabled = true;
    stopSpeech();
    const generation = speechGeneration;
    const chosenLang = resolveResponseLanguage(text);
    addMessage("user", text);
    updateInsights(text, chosenLang);
    const previousHistory = history.slice(-10);
    history.push({role:"user", content:text});
    persistConversation();
    input.value = "";
    charCount.textContent = "0 / 4000";
    input.style.height = "auto";

    const typing = document.createElement("div");
    typing.className = "typing";
    typing.textContent = "PolyLingo is thinking…";
    messagesEl.appendChild(typing);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    let reply = "";
    let speechBuffer = "";
    let firstToken = true;
    let assistantNode = null;

    try {
      const response = await fetch("/api/chat/stream", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({message:text, history:previousHistory, language:chosenLang, conversation_id:conversationId})
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.error || `Request failed (${response.status})`);
      }
      if (!response.body || !response.body.getReader) {
        throw new Error("This browser cannot stream the response. Please use a recent version of Chrome or Edge.");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      while (true) {
        const {value, done} = await reader.read();
        if (done) break;
        const piece = decoder.decode(value, {stream:true});
        if (!piece) continue;
        if (firstToken) {
          typing.remove();
          assistantNode = addMessage("assistant", "");
          firstToken = false;
          voiceStatus.textContent = speakToggle.checked ? "Reply arriving · reading as it is generated…" : "Reply arriving…";
        }
        reply += piece;
        if (assistantNode) assistantNode.textContent = reply;
        messagesEl.scrollTop = messagesEl.scrollHeight;

        if (speakToggle.checked) {
          speechBuffer += piece;
          let next;
          while ((next = takeSpeakableText(speechBuffer, false))) {
            speakChunk(next.chunk, chosenLang, generation);
            speechBuffer = next.rest;
          }
        }
      }
      if (firstToken) {
        typing.remove();
        throw new Error("The AI returned an empty response. Please try again.");
      }
      if (speakToggle.checked && speechBuffer.trim()) {
        speakChunk(speechBuffer, chosenLang, generation);
      }
      reply = reply.trim();
      if (assistantNode) assistantNode.textContent = reply;
      history.push({role:"assistant", content:reply});
      persistConversation();
      if (speakToggle.checked) {
        voiceStatus.textContent = lastTtsError || "Reply received. Audio chunks are playing as they become ready.";
      } else {
        voiceStatus.textContent = "Reply ready.";
      }
    } catch (error) {
      typing.remove();
      if (reply && assistantNode) {
        assistantNode.textContent = reply;
        history.push({role:"assistant", content:reply});
        persistConversation();
      } else {
        addMessage("assistant", error.message || "Could not contact PolyLingo.", true);
      }
      voiceStatus.textContent = error.message || "Check your connection and the VS Code terminal.";
    } finally {
      isSending = false;
      sendBtn.disabled = false;
      input.focus();
    }
  }

  sendBtn.addEventListener("click", () => sendMessage());
  input.addEventListener("input", () => {
    charCount.textContent = `${input.value.length} / 4000`;
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight,130)}px`;
  });
  input.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  function bindPromptButtons(scope = document) {
    scope.querySelectorAll("[data-message]").forEach(btn => {
      btn.addEventListener("click", () => sendMessage(btn.dataset.message));
    });
  }
  bindPromptButtons();
  currentConversation();
  saveConversations();
  if (currentConversation().messages.length) renderConversation(conversationId);
  else renderChatHistory();

  clearBtn.addEventListener("click", startNewConversation);

  languageSelect.addEventListener("change", () => {
    setText("responseLanguage", languageLabels[languageSelect.value] || "Auto-detect");
  });

  async function startRecording() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder) {
      throw new Error("This browser does not support microphone recording. Use the latest Chrome or Edge on localhost.");
    }
    const stream = await navigator.mediaDevices.getUserMedia({audio:true});
    recordedChunks = [];
    const options = {};
    if (MediaRecorder.isTypeSupported("audio/webm;codecs=opus")) options.mimeType = "audio/webm;codecs=opus";
    else if (MediaRecorder.isTypeSupported("audio/webm")) options.mimeType = "audio/webm";
    mediaRecorder = new MediaRecorder(stream, options);
    mediaRecorder.ondataavailable = e => { if (e.data && e.data.size) recordedChunks.push(e.data); };
    mediaRecorder.onerror = () => {
      voiceStatus.textContent = "Recording failed. Check browser microphone permissions.";
      stream.getTracks().forEach(t => t.stop());
      isRecording = false;
      micBtn.classList.remove("listening");
    };
    mediaRecorder.onstop = async () => {
      stream.getTracks().forEach(t => t.stop());
      isRecording = false;
      micBtn.classList.remove("listening");
      if (!recordedChunks.length) {
        voiceStatus.textContent = "No audio captured. Please try again.";
        return;
      }
      voiceStatus.textContent = "Transcribing your speech…";
      try {
        const blob = new Blob(recordedChunks, {type:mediaRecorder.mimeType || "audio/webm"});
        const form = new FormData();
        form.append("audio", blob, "polylingo-recording.webm");
        form.append("language", inputLanguageSelect.value);
        const response = await fetch("/api/transcribe", {method:"POST", body:form});
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.error || "Transcription failed.");
        input.value = data.text || "";
        charCount.textContent = `${input.value.length} / 4000`;
        voiceStatus.textContent = "Speech converted to text. Press Send to submit.";
        input.focus();
      } catch (error) {
        voiceStatus.textContent = error.message || "Voice transcription failed.";
      }
    };
    mediaRecorder.start();
    isRecording = true;
    micBtn.classList.add("listening");
    voiceStatus.textContent = "Recording… tap the microphone again to stop.";
  }

  micBtn.addEventListener("click", async () => {
    if (isRecording && mediaRecorder) {
      mediaRecorder.stop();
      return;
    }
    try {
      await startRecording();
    } catch (error) {
      voiceStatus.textContent = error.name === "NotAllowedError"
        ? "Microphone permission denied. Allow microphone access in your browser site settings."
        : (error.message || "Could not start microphone.");
    }
  });

  if (!navigator.mediaDevices) {
    voiceStatus.textContent = "For voice input, use Chrome at http://127.0.0.1:5000 and allow microphone access.";
  }
})();
