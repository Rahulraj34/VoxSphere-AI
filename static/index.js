/* ==========================================================================
   VoxSphere AI - Frontend Controller Script
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements Selection
    const micBtn = document.getElementById("micBtn");
    const micIcon = document.getElementById("micIcon");
    const soundWaves = document.getElementById("soundWaves");
    const statusBadge = document.getElementById("statusBadge");
    const statusMsg = document.getElementById("statusMsg");
    const substatusMsg = document.getElementById("substatusMsg");
    
    const voiceSelect = document.getElementById("voiceSelect");
    const muteToggle = document.getElementById("muteToggle");
    const muteIcon = document.getElementById("muteIcon");
    
    const chatFeed = document.getElementById("chatFeed");
    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");
    const clearChatBtn = document.getElementById("clearChatBtn");

    // Audio & State variables
    let isRecording = false;
    let isSpeaking = false;
    let isMuted = false;
    let mediaRecorder = null;
    let audioChunks = [];
    let voices = [];
    let currentUtterance = null;

    // API endpoints
    const API_CHAT = "/api/chat";
    const API_VOICE = "/api/voice";

    /* ==========================================================================
       1. Web Speech Synthesis (TTS Engine)
       ========================================================================== */
    
    // Initialize voices list
    function loadVoices() {
        if (!('speechSynthesis' in window)) {
            console.warn("Web Speech API not supported in this browser.");
            voiceSelect.innerHTML = `<option value="none">Not supported</option>`;
            voiceSelect.disabled = true;
            return;
        }

        voices = window.speechSynthesis.getVoices();
        
        // Clear previous options
        voiceSelect.innerHTML = "";
        
        // Add options
        voices.forEach((voice, index) => {
            const option = document.createElement("option");
            option.value = index;
            option.textContent = `${voice.name} (${voice.lang})`;
            if (voice.default) {
                option.selected = true;
            }
            voiceSelect.appendChild(option);
        });

        // Fallback option if empty (Chrome sometimes returns empty on first load)
        if (voices.length === 0) {
            const option = document.createElement("option");
            option.value = "default";
            option.textContent = "System Default Voice";
            voiceSelect.appendChild(option);
        }
    }

    // Load voices immediately and also bind event for changes (required in Chrome)
    loadVoices();
    if (window.speechSynthesis && window.speechSynthesis.onvoiceschanged !== undefined) {
        window.speechSynthesis.onvoiceschanged = loadVoices;
    }

    // Set UI to Idle state
    function setUIIdle() {
        isSpeaking = false;
        micBtn.className = "vox-sphere-button";
        soundWaves.className = "wave-visualizer";
        statusBadge.className = "status-badge status-idle";
        statusBadge.textContent = "Ready";
        statusMsg.textContent = "Click to Speak";
        statusMsg.style.color = "var(--text-primary)";
    }

    // Stop speaking
    function stopSpeaking() {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
        }
        setUIIdle();
    }

    // Speak text out loud using browser engine
    function speakText(text) {
        if (isMuted || !('speechSynthesis' in window) || !text) {
            return;
        }

        // Stop current speech
        stopSpeaking();

        // Strip markdown stars for speech synthesis to prevent verbalizing markup
        const cleanText = text.replace(/\*\*?/g, "");

        currentUtterance = new SpeechSynthesisUtterance(cleanText);
        
        // Selected voice config
        const selectedVoiceIndex = voiceSelect.value;
        if (selectedVoiceIndex !== "default" && selectedVoiceIndex !== "none" && voices[selectedVoiceIndex]) {
            currentUtterance.voice = voices[selectedVoiceIndex];
        }

        // Set speech speed slightly faster for natural feedback
        currentUtterance.rate = 1.05;

        currentUtterance.onstart = () => {
            isSpeaking = true;
            micBtn.className = "vox-sphere-button speaking";
            soundWaves.className = "wave-visualizer speaking active";
            statusBadge.className = "status-badge status-speaking";
            statusBadge.textContent = "Speaking";
            statusMsg.textContent = "AI Speaking...";
            statusMsg.style.color = "var(--color-cyan)";
        };

        currentUtterance.onend = () => {
            setUIIdle();
        };

        currentUtterance.onerror = (e) => {
            console.error("Speech Synthesis Error:", e);
            setUIIdle();
        };

        window.speechSynthesis.speak(currentUtterance);
    }

    // Toggle mute
    muteToggle.addEventListener("click", () => {
        isMuted = !isMuted;
        if (isMuted) {
            muteToggle.classList.add("muted");
            muteIcon.className = "fa-solid fa-volume-xmark";
            stopSpeaking();
        } else {
            muteToggle.classList.remove("muted");
            muteIcon.className = "fa-solid fa-volume-up";
        }
    });

    /* ==========================================================================
       2. Web Audio Capture (STT Recording)
       ========================================================================== */

    async function startRecording() {
        audioChunks = [];
        stopSpeaking(); // stop any AI speech immediately

        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            // Define MIME type - try standard WebM, fallback to defaults
            let options = { mimeType: 'audio/webm' };
            if (!MediaRecorder.isTypeSupported(options.mimeType)) {
                options = {}; // use browser default
            }

            mediaRecorder = new MediaRecorder(stream, options);
            
            mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            };

            mediaRecorder.onstop = async () => {
                // Remove mic audio stream tracks
                stream.getTracks().forEach(track => track.stop());
                
                // Process and upload audio
                const audioBlob = new Blob(audioChunks, { type: mediaRecorder.mimeType || 'audio/webm' });
                await uploadAudio(audioBlob);
            };

            mediaRecorder.start(250); // capture chunks every 250ms
            
            // Set UI recording state
            isRecording = true;
            micBtn.className = "vox-sphere-button recording";
            soundWaves.className = "wave-visualizer recording active";
            statusBadge.className = "status-badge status-listening";
            statusBadge.textContent = "Listening";
            statusMsg.textContent = "Listening...";
            statusMsg.style.color = "var(--color-red)";
            substatusMsg.textContent = "Say something then click the sphere again to submit.";
        } catch (e) {
            console.error("Microphone access failed:", e);
            alert("Could not access microphone. Please ensure permissions are granted and you are on localhost or an HTTPS connection.");
            isRecording = false;
        }
    }

    function stopRecording() {
        if (mediaRecorder && mediaRecorder.state !== "inactive") {
            mediaRecorder.stop();
        }
        isRecording = false;
        
        // Show processing state
        micBtn.className = "vox-sphere-button thinking";
        soundWaves.className = "wave-visualizer";
        statusBadge.className = "status-badge status-thinking";
        statusBadge.textContent = "Thinking";
        statusMsg.textContent = "Thinking...";
        statusMsg.style.color = "var(--color-purple)";
        substatusMsg.textContent = "Transcribing voice and generating response...";
    }

    // Toggle Mic Button Click
    micBtn.addEventListener("click", () => {
        if (isSpeaking) {
            stopSpeaking();
            return;
        }
        
        if (micBtn.classList.contains("thinking")) {
            return; // Ignore clicks during processing
        }

        if (!isRecording) {
            startRecording();
        } else {
            stopRecording();
        }
    });

    /* ==========================================================================
       3. Communication & API Helpers
       ========================================================================== */

    // Formulate FormData and post to /api/voice
    async function uploadAudio(audioBlob) {
        const formData = new FormData();
        formData.append("file", audioBlob, "recording.webm");

        try {
            const response = await fetch(API_VOICE, {
                method: "POST",
                body: formData
            });

            if (!response.ok) {
                throw new Error(`Server returned error status: ${response.status}`);
            }

            const data = await response.json();
            
            // Append transcribed human text and agent response
            appendMessage("user", data.transcript);
            appendMessage("assistant", data.response);
            
            // Synthesize voice output
            speakText(data.response);
            
        } catch (error) {
            console.error("Voice Upload Error:", error);
            appendMessage("assistant", `[Error] Failed to process voice input: ${error.message}`);
            setUIIdle();
        } finally {
            if (!isSpeaking) {
                setUIIdle();
            }
            substatusMsg.textContent = "VoxSphere processes your microphone audio fully offline.";
        }
    }

    // Send text message to /api/chat
    async function sendTextMessage(message) {
        appendMessage("user", message);
        
        // Set processing UI status
        micBtn.className = "vox-sphere-button thinking";
        statusBadge.className = "status-badge status-thinking";
        statusBadge.textContent = "Thinking";
        statusMsg.textContent = "Thinking...";
        statusMsg.style.color = "var(--color-purple)";

        try {
            const response = await fetch(API_CHAT, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ message: message })
            });

            if (!response.ok) {
                throw new Error(`Server returned error status: ${response.status}`);
            }

            const data = await response.json();
            
            // Append response and speak it
            appendMessage("assistant", data.response);
            speakText(data.response);

        } catch (error) {
            console.error("Text Send Error:", error);
            appendMessage("assistant", `[Error] Failed to get response: ${error.message}`);
            setUIIdle();
        } finally {
            if (!isSpeaking) {
                setUIIdle();
            }
        }
    }

    /* ==========================================================================
       4. UI Utilities & Formatting
       ========================================================================== */

    // Format text with basic markdown (bold text **)
    function formatMarkdown(text) {
        if (!text) return "";
        // Escape HTML to prevent XSS
        let safeText = text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");

        // Parse Bold (**text**)
        safeText = safeText.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
        
        // Parse Code blocks (`code`)
        safeText = safeText.replace(/`(.*?)`/g, "<code>$1</code>");

        // Parse linebreaks
        return safeText.replace(/\n/g, "<br>");
    }

    // Append a message bubble to the chat feed
    function appendMessage(sender, text) {
        const wrapper = document.createElement("div");
        wrapper.className = `message-wrapper ${sender}`;

        // Create avatar icon container
        const avatar = document.createElement("div");
        avatar.className = "message-avatar";
        if (sender === "user") {
            avatar.innerHTML = '<i class="fa-solid fa-user"></i>';
        } else {
            avatar.innerHTML = '<i class="fa-solid fa-robot"></i>';
        }

        const content = document.createElement("div");
        content.className = "message-content";

        const bubble = document.createElement("div");
        bubble.className = "message-bubble";
        bubble.innerHTML = formatMarkdown(text);

        const time = document.createElement("span");
        time.className = "message-time";
        const now = new Date();
        time.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        content.appendChild(bubble);
        content.appendChild(time);
        
        wrapper.appendChild(avatar);
        wrapper.appendChild(content);
        chatFeed.appendChild(wrapper);

        // Auto Scroll Chat
        chatFeed.scrollTop = chatFeed.scrollHeight;
    }

    // Form submission listener
    chatForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const text = chatInput.value.trim();
        if (!text) return;

        chatInput.value = "";
        sendTextMessage(text);
    });

    // Clear feed listener
    clearChatBtn.addEventListener("click", () => {
        chatFeed.innerHTML = "";
        stopSpeaking();
        appendMessage("assistant", "Dialogue cleared. I am ready for new queries.");
    });
});
