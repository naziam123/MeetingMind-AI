/**
 * app.js - Frontend Controller for MeetingMind AI
 * Handles Tab navigation, MediaRecorder, REST API integration, CRUD action tracking, and exports.
 */

// Global State
let currentMeeting = null;
let sampleDatasets = [];
let allActionItems = [];
let mediaRecorder = null;
let audioChunks = [];
let recordedAudioBlob = null;
let recordTimerInterval = null;
let recordSeconds = 0;

document.addEventListener("DOMContentLoaded", () => {
    initTabs();
    initInputModes();
    initSamples();
    initAudioRecorder();
    initDropZone();
    initFormSubmit();
    initActionTracker();
    initSettings();
    initExportDropdown();
    refreshStats();
    loadMeetingHistory();
    loadAllActions();
    initDatasetsBenchmark();
});

/* ================= 1. TAB NAVIGATION ================= */
function initTabs() {
    const tabs = document.querySelectorAll(".nav-tab");
    tabs.forEach(tab => {
        tab.addEventListener("click", () => {
            const targetId = tab.getAttribute("data-target");
            switchTab(targetId);
        });
    });

    document.querySelectorAll(".btn-jump-analyze").forEach(btn => {
        btn.addEventListener("click", () => switchTab("tab-analyze"));
    });

    const jumpTracker = document.getElementById("jump-to-tracker-btn");
    if (jumpTracker) {
        jumpTracker.addEventListener("click", () => switchTab("tab-actions"));
    }
}

function switchTab(targetId) {
    document.querySelectorAll(".nav-tab").forEach(t => {
        const isActive = t.getAttribute("data-target") === targetId;
        t.classList.toggle("active", isActive);
        t.classList.toggle("border-indigo-600", isActive);
        t.classList.toggle("text-indigo-600", isActive);
        t.classList.toggle("border-transparent", !isActive);
        t.classList.toggle("text-slate-500", !isActive);
    });

    document.querySelectorAll(".tab-pane").forEach(pane => {
        pane.classList.toggle("hidden", pane.id !== targetId);
    });
}

/* ================= 2. INPUT MODES (SAMPLE / TRANSCRIPT / AUDIO / MIC) ================= */
function initInputModes() {
    const modeButtons = document.querySelectorAll(".input-mode-btn");
    modeButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            modeButtons.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");

            const mode = btn.getAttribute("data-mode");
            document.querySelectorAll(".input-mode-section").forEach(sec => sec.classList.add("hidden"));
            const targetSection = document.getElementById(`mode-${mode}`);
            if (targetSection) targetSection.classList.remove("hidden");
        });
    });
}

/* ================= 3. SAMPLE DATASETS ================= */
async function initSamples() {
    try {
        const resp = await fetch("/api/samples");
        sampleDatasets = await resp.json();
        const select = document.getElementById("sample-select");
        select.innerHTML = '<option value="">-- Choose a standard meeting sample --</option>';

        sampleDatasets.forEach((s, idx) => {
            const opt = document.createElement("option");
            opt.value = idx;
            opt.textContent = `${s.title} (${s.source || "Meeting"})`;
            select.appendChild(opt);
        });

        // Default selection: Sample 1 (AMI Corpus)
        if (sampleDatasets.length > 0) {
            select.selectedIndex = 1;
            loadSampleIntoForm(0);
        }

        select.addEventListener("change", (e) => {
            const idx = e.target.value;
            if (idx !== "") {
                loadSampleIntoForm(parseInt(idx));
            }
        });
    } catch (err) {
        console.error("Failed to load sample meetings:", err);
    }
}

function loadSampleIntoForm(idx) {
    const sample = sampleDatasets[idx];
    if (!sample) return;
    document.getElementById("meeting-title").value = sample.title;
    document.getElementById("meeting-duration").value = sample.duration || "25 mins";
    document.getElementById("transcript-input").value = sample.transcript;
    document.getElementById("sample-duration-badge").textContent = `Duration: ${sample.duration || "N/A"}`;
}

/* ================= 4. AUDIO RECORDING WITH MIC ================= */
function initAudioRecorder() {
    const recordBtn = document.getElementById("record-btn");
    const recordStatus = document.getElementById("record-status");
    const recordTimer = document.getElementById("record-timer");
    const audioPlayback = document.getElementById("recorded-audio-playback");

    let isRecording = false;

    recordBtn.addEventListener("click", async () => {
        if (!isRecording) {
            // Start recording
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream);
                audioChunks = [];

                mediaRecorder.ondataavailable = (e) => {
                    if (e.data.size > 0) audioChunks.push(e.data);
                };

                mediaRecorder.onstop = () => {
                    recordedAudioBlob = new Blob(audioChunks, { type: "audio/wav" });
                    const audioUrl = URL.createObjectURL(recordedAudioBlob);
                    audioPlayback.src = audioUrl;
                    audioPlayback.classList.remove("hidden");
                    recordStatus.textContent = "Audio Captured (Ready to Analyze)";
                    recordStatus.className = "text-sm font-bold text-emerald-600";
                    stream.getTracks().forEach(track => track.stop());
                };

                mediaRecorder.start();
                isRecording = true;
                recordBtn.classList.add("animate-pulse", "bg-rose-800");
                recordStatus.textContent = "Recording in progress...";
                recordStatus.className = "text-sm font-bold text-rose-600";

                recordSeconds = 0;
                recordTimerInterval = setInterval(() => {
                    recordSeconds++;
                    const mins = String(Math.floor(recordSeconds / 60)).padStart(2, "0");
                    const secs = String(recordSeconds % 60).padStart(2, "0");
                    recordTimer.textContent = `${mins}:${secs}`;
                }, 1000);
            } catch (err) {
                alert("Microphone access was denied or not supported by browser: " + err.message);
            }
        } else {
            // Stop recording
            if (mediaRecorder && mediaRecorder.state !== "inactive") {
                mediaRecorder.stop();
            }
            clearInterval(recordTimerInterval);
            isRecording = false;
            recordBtn.classList.remove("animate-pulse", "bg-rose-800");
        }
    });
}

/* ================= 5. FILE DRAG & DROP ================= */
function initDropZone() {
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("audio-file-input");
    const audioNameBadge = document.getElementById("selected-audio-name");

    dropZone.addEventListener("click", () => fileInput.click());

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("border-indigo-500", "bg-indigo-50/50");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("border-indigo-500", "bg-indigo-50/50");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("border-indigo-500", "bg-indigo-50/50");
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            fileInput.files = e.dataTransfer.files;
            showSelectedFile(fileInput.files[0]);
        }
    });

    fileInput.addEventListener("change", () => {
        if (fileInput.files && fileInput.files.length > 0) {
            showSelectedFile(fileInput.files[0]);
        }
    });

    function showSelectedFile(file) {
        audioNameBadge.textContent = `Selected: ${file.name} (${Math.round(file.size / 1024)} KB)`;
        audioNameBadge.classList.remove("hidden");
    }
}

/* ================= 6. FORM SUBMISSION & ANALYSIS ================= */
function initFormSubmit() {
    const form = document.getElementById("analyze-form");
    const loading = document.getElementById("analysis-loading");
    const submitBtn = document.getElementById("submit-btn");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const title = document.getElementById("meeting-title").value.trim();
        const duration = document.getElementById("meeting-duration").value.trim();
        const summaryStyle = document.getElementById("summary-style").value;
        const activeMode = document.querySelector(".input-mode-btn.active").getAttribute("data-mode");

        const formData = new FormData();
        formData.append("title", title);
        formData.append("duration", duration);
        formData.append("summary_style", summaryStyle);

        // Include saved AI settings if available
        const savedProvider = localStorage.getItem("preferred_provider") || "gemini";
        const savedApiKey = localStorage.getItem("custom_api_key") || "";
        formData.append("provider", savedProvider);
        if (savedApiKey) formData.append("api_key", savedApiKey);

        // Prepare content based on active mode
        if (activeMode === "audio") {
            const fileInput = document.getElementById("audio-file-input");
            if (!fileInput.files || fileInput.files.length === 0) {
                alert("Please select or drop an audio file.");
                return;
            }
            formData.append("audio", fileInput.files[0]);
        } else if (activeMode === "record") {
            if (!recordedAudioBlob) {
                alert("Please record audio using the microphone button first.");
                return;
            }
            formData.append("audio", recordedAudioBlob, "microphone_recording.wav");
        } else {
            // Transcript or Sample
            const transcript = document.getElementById("transcript-input").value.trim();
            if (!transcript) {
                alert("Please enter or select a meeting transcript.");
                return;
            }
            formData.append("transcript", transcript);
        }

        // UI Loading State
        loading.classList.remove("hidden");
        submitBtn.disabled = true;
        submitBtn.classList.add("opacity-50", "cursor-not-allowed");

        try {
            const resp = await fetch("/api/analyze", {
                method: "POST",
                body: formData
            });

            const data = await resp.json();

            if (!resp.ok) {
                throw new Error(data.error || "Analysis failed");
            }

            // Successfully analyzed!
            currentMeeting = data.meeting;
            renderMeetingIntelligence(currentMeeting);
            refreshStats();
            loadMeetingHistory();
            loadAllActions();

            // Switch to Intelligence Tab
            switchTab("tab-summary");
        } catch (err) {
            alert("Error analyzing meeting: " + err.message);
        } finally {
            loading.classList.add("hidden");
            submitBtn.disabled = false;
            submitBtn.classList.remove("opacity-50", "cursor-not-allowed");
        }
    });
}

/* ================= 7. RENDER MEETING INTELLIGENCE ================= */
function renderMeetingIntelligence(meeting) {
    if (!meeting) return;

    document.getElementById("no-meeting-selected").classList.add("hidden");
    const container = document.getElementById("meeting-details-container");
    container.classList.remove("hidden");

    // Header Metadata
    document.getElementById("view-meeting-title").textContent = meeting.title;
    document.getElementById("view-meeting-date").innerHTML = `<i class="fa-regular fa-calendar mr-1"></i> ${meeting.meeting_date}`;
    document.getElementById("view-meeting-duration").innerHTML = `<i class="fa-regular fa-clock mr-1"></i> ${meeting.duration}`;
    document.getElementById("view-meeting-model").textContent = meeting.ai_model || "AI Intelligence Engine";
    document.getElementById("view-actions-count").textContent = meeting.action_items ? meeting.action_items.length : 0;

    // Executive Summary
    document.getElementById("view-meeting-summary").textContent = meeting.summary;

    // Key Decisions
    const decisionsContainer = document.getElementById("view-meeting-decisions");
    decisionsContainer.innerHTML = "";
    if (meeting.decisions && meeting.decisions.length > 0) {
        meeting.decisions.forEach(dec => {
            const div = document.createElement("div");
            div.className = "flex items-start space-x-2.5 p-3 rounded-xl bg-emerald-50/60 border border-emerald-100 text-xs text-slate-800";
            div.innerHTML = `
                <i class="fa-solid fa-circle-check text-emerald-600 mt-0.5"></i>
                <span class="font-medium leading-relaxed">${escapeHtml(dec)}</span>
            `;
            decisionsContainer.appendChild(div);
        });
    } else {
        decisionsContainer.innerHTML = '<p class="text-xs text-slate-400">No explicit decisions recorded.</p>';
    }

    // Key Topics
    const topicsContainer = document.getElementById("view-meeting-topics");
    topicsContainer.innerHTML = "";
    if (meeting.key_topics && meeting.key_topics.length > 0) {
        meeting.key_topics.forEach(t => {
            const badge = document.createElement("span");
            badge.className = "px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 text-xs font-semibold border border-indigo-100";
            badge.textContent = t;
            topicsContainer.appendChild(badge);
        });
    }

    // Participants
    const participantsContainer = document.getElementById("view-meeting-participants");
    participantsContainer.innerHTML = "";
    if (meeting.participants && meeting.participants.length > 0) {
        meeting.participants.forEach(p => {
            const div = document.createElement("div");
            div.className = "flex items-center space-x-2 text-xs font-semibold text-slate-700 bg-slate-50 p-2 rounded-lg border border-slate-100";
            div.innerHTML = `
                <div class="w-6 h-6 rounded-full bg-violet-100 text-violet-700 flex items-center justify-center text-2xs font-bold uppercase">
                    ${escapeHtml(p.slice(0, 2))}
                </div>
                <span>${escapeHtml(p)}</span>
            `;
            participantsContainer.appendChild(div);
        });
    } else {
        participantsContainer.innerHTML = '<p class="text-xs text-slate-400">Attendees inferred from transcript dialogue.</p>';
    }

    // Raw Transcript
    document.getElementById("view-raw-transcript").textContent = meeting.raw_transcript;

    // Copy Summary Button
    const copyBtn = document.getElementById("copy-summary-btn");
    copyBtn.onclick = () => {
        navigator.clipboard.writeText(meeting.summary);
        copyBtn.innerHTML = '<i class="fa-solid fa-check text-emerald-600"></i> <span>Copied!</span>';
        setTimeout(() => {
            copyBtn.innerHTML = '<i class="fa-regular fa-copy"></i> <span>Copy</span>';
        }, 2000);
    };
}

/* ================= 8. ACTION TRACKER (CRUD & FILTERS) ================= */
function initActionTracker() {
    // Status Filter buttons
    const statusBtns = document.querySelectorAll(".action-filter-status");
    statusBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            statusBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            filterAndRenderActions();
        });
    });

    // Priority filter dropdown
    const prioritySelect = document.getElementById("action-filter-priority");
    prioritySelect.addEventListener("change", filterAndRenderActions);

    // Search input
    const searchInput = document.getElementById("action-search");
    searchInput.addEventListener("input", filterAndRenderActions);

    // Add New Action Modal trigger
    const addBtn = document.getElementById("add-action-btn");
    addBtn.addEventListener("click", () => {
        if (!currentMeeting && (!allActionItems || allActionItems.length === 0)) {
            alert("Please analyze a meeting first before adding tasks.");
            return;
        }
        openActionModal();
    });

    // Modal Form Submit
    const actionForm = document.getElementById("action-form");
    actionForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const actionId = document.getElementById("modal-action-id").value;
        const meetingId = document.getElementById("modal-meeting-id").value || (currentMeeting ? currentMeeting.id : 1);
        const task = document.getElementById("modal-action-task").value.trim();
        const assignee = document.getElementById("modal-action-assignee").value.trim();
        const dueDate = document.getElementById("modal-action-due").value.trim();
        const priority = document.getElementById("modal-action-priority").value;
        const status = document.getElementById("modal-action-status").value;

        const payload = { meeting_id: parseInt(meetingId), task, assignee, due_date: dueDate, priority, status };

        try {
            if (actionId) {
                // Update
                const resp = await fetch(`/api/actions/${actionId}`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                if (!resp.ok) throw new Error("Update failed");
            } else {
                // Create
                const resp = await fetch("/api/actions", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                if (!resp.ok) throw new Error("Creation failed");
            }

            closeModals();
            loadAllActions();
            refreshStats();
            if (currentMeeting) {
                const refreshedMeeting = await (await fetch(`/api/meetings/${currentMeeting.id}`)).json();
                currentMeeting = refreshedMeeting;
                renderMeetingIntelligence(currentMeeting);
            }
        } catch (err) {
            alert("Failed to save action item: " + err.message);
        }
    });
}

async function loadAllActions() {
    try {
        const resp = await fetch("/api/actions");
        allActionItems = await resp.json();
        filterAndRenderActions();

        const badge = document.getElementById("tab-action-count");
        if (allActionItems.length > 0) {
            badge.textContent = allActionItems.length;
            badge.classList.remove("hidden");
        } else {
            badge.classList.add("hidden");
        }
    } catch (err) {
        console.error("Failed to load actions:", err);
    }
}

function filterAndRenderActions() {
    const activeStatusBtn = document.querySelector(".action-filter-status.active");
    const statusFilter = activeStatusBtn ? activeStatusBtn.getAttribute("data-status") : "";
    const priorityFilter = document.getElementById("action-filter-priority").value;
    const query = (document.getElementById("action-search").value || "").toLowerCase().trim();

    const filtered = allActionItems.filter(item => {
        const matchesStatus = !statusFilter || item.status === statusFilter;
        const matchesPriority = !priorityFilter || item.priority === priorityFilter;
        const matchesQuery = !query || 
            item.task.toLowerCase().includes(query) || 
            item.assignee.toLowerCase().includes(query) ||
            (item.meeting_title && item.meeting_title.toLowerCase().includes(query));
        return matchesStatus && matchesPriority && matchesQuery;
    });

    const container = document.getElementById("actions-list-container");
    const emptyMsg = document.getElementById("no-actions-msg");
    container.innerHTML = "";

    if (filtered.length === 0) {
        emptyMsg.classList.remove("hidden");
        return;
    }
    emptyMsg.classList.add("hidden");

    filtered.forEach(action => {
        const card = document.createElement("div");
        card.className = "flex flex-col sm:flex-row sm:items-center justify-between p-4 rounded-xl border border-slate-200 bg-white hover:border-indigo-200 transition shadow-xs gap-3";

        const priorityClass = `badge-priority-${action.priority.toLowerCase()}`;
        const statusClass = `badge-status-${action.status.toLowerCase().replace(" ", "-")}`;
        const isDone = action.status === "Completed";

        card.innerHTML = `
            <div class="flex items-start space-x-3 flex-grow">
                <button type="button" class="btn-toggle-status mt-0.5 w-5 h-5 rounded-md border flex items-center justify-center transition ${isDone ? 'bg-emerald-600 border-emerald-600 text-white' : 'border-slate-300 hover:border-indigo-500 text-transparent'}" data-id="${action.id}" data-current="${action.status}">
                    <i class="fa-solid fa-check text-2xs"></i>
                </button>
                <div class="space-y-1">
                    <div class="text-sm font-semibold text-slate-800 ${isDone ? 'line-through text-slate-400' : ''}">
                        ${escapeHtml(action.task)}
                    </div>
                    <div class="flex flex-wrap items-center gap-2 text-2xs font-medium text-slate-500">
                        <span class="flex items-center space-x-1">
                            <i class="fa-regular fa-user text-slate-400"></i>
                            <span class="font-bold text-slate-700">${escapeHtml(action.assignee)}</span>
                        </span>
                        <span>•</span>
                        <span class="flex items-center space-x-1">
                            <i class="fa-regular fa-calendar-check text-slate-400"></i>
                            <span>${escapeHtml(action.due_date || 'TBD')}</span>
                        </span>
                        <span>•</span>
                        <span class="px-2 py-0.5 rounded-md text-2xs font-semibold ${priorityClass}">${action.priority} Priority</span>
                        <span class="px-2 py-0.5 rounded-md text-2xs font-semibold ${statusClass}">${action.status}</span>
                        ${action.meeting_title ? `<span class="text-slate-400 font-normal">(${escapeHtml(action.meeting_title)})</span>` : ''}
                    </div>
                </div>
            </div>

            <!-- Action Item Edit / Delete Buttons -->
            <div class="flex items-center space-x-1.5 self-end sm:self-center">
                <button type="button" class="btn-edit-action p-2 rounded-lg text-slate-400 hover:text-indigo-600 hover:bg-indigo-50 transition" data-id="${action.id}" title="Edit Task">
                    <i class="fa-regular fa-pen-to-square text-xs"></i>
                </button>
                <button type="button" class="btn-delete-action p-2 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition" data-id="${action.id}" title="Delete Task">
                    <i class="fa-regular fa-trash-can text-xs"></i>
                </button>
            </div>
        `;

        // Toggle Status Handler
        card.querySelector(".btn-toggle-status").addEventListener("click", async () => {
            const nextStatus = action.status === "Completed" ? "Pending" : "Completed";
            await toggleActionStatus(action.id, nextStatus);
        });

        // Edit Handler
        card.querySelector(".btn-edit-action").addEventListener("click", () => {
            openActionModal(action);
        });

        // Delete Handler
        card.querySelector(".btn-delete-action").addEventListener("click", async () => {
            if (confirm(`Delete action item "${action.task}"?`)) {
                await deleteAction(action.id);
            }
        });

        container.appendChild(card);
    });
}

async function toggleActionStatus(actionId, newStatus) {
    try {
        const resp = await fetch(`/api/actions/${actionId}/status`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: newStatus })
        });
        if (resp.ok) {
            loadAllActions();
            refreshStats();
        }
    } catch (err) {
        console.error("Failed to toggle status:", err);
    }
}

async function deleteAction(actionId) {
    try {
        const resp = await fetch(`/api/actions/${actionId}`, { method: "DELETE" });
        if (resp.ok) {
            loadAllActions();
            refreshStats();
        }
    } catch (err) {
        console.error("Failed to delete action:", err);
    }
}

function openActionModal(action = null) {
    const modal = document.getElementById("action-modal");
    const modalTitle = document.getElementById("action-modal-title");

    if (action) {
        modalTitle.textContent = "Edit Action Item";
        document.getElementById("modal-action-id").value = action.id;
        document.getElementById("modal-meeting-id").value = action.meeting_id;
        document.getElementById("modal-action-task").value = action.task;
        document.getElementById("modal-action-assignee").value = action.assignee;
        document.getElementById("modal-action-due").value = action.due_date;
        document.getElementById("modal-action-priority").value = action.priority;
        document.getElementById("modal-action-status").value = action.status;
    } else {
        modalTitle.textContent = "Add New Action Item";
        document.getElementById("modal-action-id").value = "";
        document.getElementById("modal-meeting-id").value = currentMeeting ? currentMeeting.id : "";
        document.getElementById("modal-action-task").value = "";
        document.getElementById("modal-action-assignee").value = "";
        document.getElementById("modal-action-due").value = "Next Week";
        document.getElementById("modal-action-priority").value = "Medium";
        document.getElementById("modal-action-status").value = "Pending";
    }

    modal.classList.remove("hidden");
}

/* ================= 9. MEETING HISTORY ================= */
async function loadMeetingHistory() {
    try {
        const resp = await fetch("/api/meetings");
        const meetings = await resp.json();
        const container = document.getElementById("meetings-history-list");
        const emptyMsg = document.getElementById("no-history-msg");
        const countBadge = document.getElementById("history-count-badge");

        countBadge.textContent = `${meetings.length} Meetings`;
        container.innerHTML = "";

        if (meetings.length === 0) {
            emptyMsg.classList.remove("hidden");
            return;
        }
        emptyMsg.classList.add("hidden");

        meetings.forEach(m => {
            const item = document.createElement("div");
            item.className = "py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/70 px-2 rounded-xl transition";

            item.innerHTML = `
                <div class="space-y-1">
                    <div class="flex items-center space-x-2">
                        <span class="text-xs text-slate-400 font-medium">${m.meeting_date}</span>
                        <span class="text-2xs font-semibold px-2 py-0.5 rounded-md bg-indigo-50 text-indigo-700">${m.duration || "N/A"}</span>
                    </div>
                    <h4 class="font-bold text-sm text-slate-900">${escapeHtml(m.title)}</h4>
                    <p class="text-xs text-slate-500 line-clamp-1 max-w-xl">${escapeHtml(m.summary)}</p>
                </div>

                <div class="flex items-center space-x-2 self-end sm:self-center">
                    <span class="text-xs font-semibold text-slate-600 bg-slate-100 px-2.5 py-1 rounded-lg">
                        ${m.completed_actions}/${m.total_actions} Actions
                    </span>
                    <button type="button" class="btn-open-history px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-50 text-indigo-600 hover:bg-indigo-100 transition" data-id="${m.id}">
                        Open
                    </button>
                    <button type="button" class="btn-delete-meeting p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition" data-id="${m.id}">
                        <i class="fa-regular fa-trash-can text-xs"></i>
                    </button>
                </div>
            `;

            item.querySelector(".btn-open-history").addEventListener("click", async () => {
                const meetingResp = await fetch(`/api/meetings/${m.id}`);
                currentMeeting = await meetingResp.json();
                renderMeetingIntelligence(currentMeeting);
                switchTab("tab-summary");
            });

            item.querySelector(".btn-delete-meeting").addEventListener("click", async () => {
                if (confirm(`Delete meeting "${m.title}" and its actions?`)) {
                    await fetch(`/api/meetings/${m.id}`, { method: "DELETE" });
                    loadMeetingHistory();
                    loadAllActions();
                    refreshStats();
                    if (currentMeeting && currentMeeting.id === m.id) {
                        currentMeeting = null;
                        document.getElementById("meeting-details-container").classList.add("hidden");
                        document.getElementById("no-meeting-selected").classList.remove("hidden");
                    }
                }
            });

            container.appendChild(item);
        });
    } catch (err) {
        console.error("Failed to load meeting history:", err);
    }
}

/* ================= 10. STATS REFRESH ================= */
async function refreshStats() {
    try {
        const resp = await fetch("/api/stats");
        const stats = await resp.json();
        document.getElementById("stat-meetings").textContent = stats.total_meetings;
        document.getElementById("stat-actions").textContent = stats.total_actions - stats.completed_actions;
        document.getElementById("stat-completed").textContent = stats.completed_actions;
    } catch (err) {
        console.error("Failed to refresh stats:", err);
    }
}

/* ================= 11. EXPORT DROPDOWN ================= */
function initExportDropdown() {
    const btn = document.getElementById("export-dropdown-btn");
    const menu = document.getElementById("export-menu");

    btn.addEventListener("click", (e) => {
        e.stopPropagation();
        menu.classList.toggle("hidden");
    });

    document.addEventListener("click", () => {
        menu.classList.add("hidden");
    });

    document.querySelectorAll(".export-opt").forEach(opt => {
        opt.addEventListener("click", (e) => {
            e.preventDefault();
            if (!currentMeeting) {
                alert("No meeting currently loaded to export.");
                return;
            }
            const format = opt.getAttribute("data-format");
            window.location.href = `/api/export/${currentMeeting.id}/${format}`;
        });
    });
}

/* ================= 12. SETTINGS & API MODAL ================= */
function initSettings() {
    const settingsModal = document.getElementById("settings-modal");
    const openBtn = document.getElementById("open-settings-btn");
    const quickLink = document.getElementById("quick-settings-link");
    const saveBtn = document.getElementById("save-settings-btn");
    const providerSelect = document.getElementById("setting-provider");
    const apiKeyInput = document.getElementById("setting-api-key");
    const activeEngineName = document.getElementById("active-engine-name");

    const openModal = () => {
        providerSelect.value = localStorage.getItem("preferred_provider") || "gemini";
        apiKeyInput.value = localStorage.getItem("custom_api_key") || "";
        settingsModal.classList.remove("hidden");
    };

    openBtn.addEventListener("click", openModal);
    if (quickLink) quickLink.addEventListener("click", openModal);

    saveBtn.addEventListener("click", () => {
        localStorage.setItem("preferred_provider", providerSelect.value);
        localStorage.setItem("custom_api_key", apiKeyInput.value.trim());
        updateEngineBadge();
        closeModals();
    });

    // Close buttons on all modals
    document.querySelectorAll(".close-modal-btn").forEach(btn => {
        btn.addEventListener("click", closeModals);
    });

    document.querySelectorAll(".modal-overlay").forEach(modal => {
        modal.addEventListener("click", (e) => {
            if (e.target === modal) closeModals();
        });
    });

    function updateEngineBadge() {
        const prov = localStorage.getItem("preferred_provider") || "gemini";
        const provMap = {
            gemini: "Google Gemini (Flash)",
            groq: "Groq (Llama 3.3 + Whisper)",
            openai: "OpenAI (GPT-4o mini)",
            demo: "Smart NLP Offline Demo"
        };
        activeEngineName.textContent = provMap[prov] || "Gemini / Groq / Fallback";
    }

    updateEngineBadge();
}

function closeModals() {
    document.querySelectorAll(".modal-overlay").forEach(m => m.classList.add("hidden"));
}

/* Helper to prevent XSS */
function escapeHtml(text) {
    if (!text) return "";
    return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

/* ================= 13. DATASETS & BENCHMARK EVALUATOR ================= */
let loadedBenchmarks = [];

async function initDatasetsBenchmark() {
    const select = document.getElementById("benchmark-dataset-select");
    const runBtn = document.getElementById("run-benchmark-btn");
    const loading = document.getElementById("benchmark-loading");
    const display = document.getElementById("benchmark-metrics-display");

    if (!select || !runBtn) return;

    try {
        const resp = await fetch("/api/datasets");
        loadedBenchmarks = await resp.json();

        select.innerHTML = "";
        loadedBenchmarks.forEach((b, idx) => {
            const opt = document.createElement("option");
            opt.value = b.dataset_id;
            opt.textContent = `[${b.corpus}] ${b.meeting_title} (${b.dataset_id})`;
            select.appendChild(opt);
        });

        // Pre-select first item
        if (loadedBenchmarks.length > 0) {
            select.selectedIndex = 0;
        }
    } catch (err) {
        console.error("Failed to load benchmark datasets:", err);
        select.innerHTML = '<option value="">Failed to load datasets</option>';
    }

    runBtn.addEventListener("click", async () => {
        const selectedId = select.value;
        if (!selectedId) {
            alert("Please select a benchmark dataset.");
            return;
        }

        loading.classList.remove("hidden");
        display.classList.add("hidden");
        runBtn.disabled = true;

        try {
            const provider = localStorage.getItem("preferred_provider") || "gemini";
            const apiKey = localStorage.getItem("custom_api_key") || "";

            const resp = await fetch("/api/datasets/evaluate", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    dataset_id: selectedId,
                    provider: provider,
                    api_key: apiKey
                })
            });

            const data = await resp.json();
            if (!resp.ok || !data.success || !data.results || data.results.length === 0) {
                throw new Error(data.error || "Evaluation failed");
            }

            const res = data.results[0];
            renderBenchmarkResults(res);
            display.classList.remove("hidden");
        } catch (err) {
            alert("Benchmark evaluation error: " + err.message);
        } finally {
            loading.classList.add("hidden");
            runBtn.disabled = false;
        }
    });
}

function renderBenchmarkResults(res) {
    const m = res.metrics;

    // ROUGE-1
    document.getElementById("score-rouge-1").textContent = `${m.rouge_1.f1}%`;
    document.getElementById("score-rouge-1-sub").textContent = `P: ${m.rouge_1.precision}% | R: ${m.rouge_1.recall}%`;

    // ROUGE-2
    document.getElementById("score-rouge-2").textContent = `${m.rouge_2.f1}%`;
    document.getElementById("score-rouge-2-sub").textContent = `P: ${m.rouge_2.precision}% | R: ${m.rouge_2.recall}%`;

    // ROUGE-L
    document.getElementById("score-rouge-l").textContent = `${m.rouge_l.f1}%`;
    document.getElementById("score-rouge-l-sub").textContent = `P: ${m.rouge_l.precision}% | R: ${m.rouge_l.recall}%`;

    // Action Items F1
    document.getElementById("score-action-f1").textContent = `${m.action_items.f1}%`;
    document.getElementById("score-action-sub").textContent = `P: ${m.action_items.precision}% | R: ${m.action_items.recall}% (${m.action_items.true_positives}/${m.action_items.ground_truth_count} matched)`;

    // Model name
    document.getElementById("benchmark-tested-model").textContent = res.model_tested || "AI Model";

    // Summaries
    document.getElementById("benchmark-gt-summary").textContent = res.ground_truth_summary || "N/A";
    document.getElementById("benchmark-pred-summary").textContent = res.predicted_summary || "N/A";

    // Ground Truth Decisions
    const gtDecDiv = document.getElementById("benchmark-gt-decisions");
    gtDecDiv.innerHTML = "";
    (res.ground_truth_decisions || []).forEach(d => {
        const item = document.createElement("div");
        item.className = "flex items-start space-x-1.5 p-2 rounded-lg bg-emerald-100/60 text-emerald-950 font-medium";
        item.innerHTML = `<i class="fa-solid fa-check text-emerald-600 mt-0.5 mr-1"></i><span>${escapeHtml(d)}</span>`;
        gtDecDiv.appendChild(item);
    });

    // Predicted Decisions
    const predDecDiv = document.getElementById("benchmark-pred-decisions");
    predDecDiv.innerHTML = "";
    (res.predicted_decisions || []).forEach(d => {
        const item = document.createElement("div");
        item.className = "flex items-start space-x-1.5 p-2 rounded-lg bg-indigo-100/60 text-indigo-950 font-medium";
        item.innerHTML = `<i class="fa-solid fa-brain text-indigo-600 mt-0.5 mr-1"></i><span>${escapeHtml(d)}</span>`;
        predDecDiv.appendChild(item);
    });

    // Ground Truth Actions
    const gtActDiv = document.getElementById("benchmark-gt-actions");
    gtActDiv.innerHTML = "";
    (res.ground_truth_actions || []).forEach(a => {
        const item = document.createElement("div");
        item.className = "p-2 rounded-lg bg-white border border-slate-200 text-2xs space-y-0.5";
        item.innerHTML = `
            <div class="font-bold text-slate-800">${escapeHtml(a.task)}</div>
            <div class="text-slate-500">Owner: <span class="font-semibold text-slate-700">${escapeHtml(a.assignee)}</span> | Due: <span class="font-semibold text-slate-700">${escapeHtml(a.due_date || 'TBD')}</span></div>
        `;
        gtActDiv.appendChild(item);
    });

    // Predicted Actions
    const predActDiv = document.getElementById("benchmark-pred-actions");
    predActDiv.innerHTML = "";
    (res.predicted_actions || []).forEach(a => {
        const item = document.createElement("div");
        item.className = "p-2 rounded-lg bg-white border border-indigo-200 text-2xs space-y-0.5";
        item.innerHTML = `
            <div class="font-bold text-indigo-900">${escapeHtml(a.task)}</div>
            <div class="text-slate-500">Owner: <span class="font-semibold text-slate-700">${escapeHtml(a.assignee)}</span> | Due: <span class="font-semibold text-slate-700">${escapeHtml(a.due_date || 'TBD')}</span></div>
        `;
        predActDiv.appendChild(item);
    });
}
