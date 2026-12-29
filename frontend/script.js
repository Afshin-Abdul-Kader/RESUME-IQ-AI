
const $ = id => document.getElementById(id);

let resumeId = null;
let interviewId = null;
let currentQuestion = null;

// ==============================
// GENERAL UTILITIES
// ==============================

function toast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.add("show");
    setTimeout(() => t.classList.remove("show"), 2800);
}

function addMessage(text, who = "assistant") {
    const row = document.createElement("div");
    row.className = `message ${who}`;

    if (who === "assistant") {
        const av = document.createElement("div");
        av.className = "bot-avatar";
        av.textContent = "✦";
        row.append(av);
    }

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;

    row.append(bubble);
    $("messages").append(row);
    $("messages").scrollTop = $("messages").scrollHeight;
}

async function api(url, body, method = "POST") {
    const isForm = body instanceof FormData;

    const response = await fetch(url, {
        method,
        headers: isForm ? {} : { "Content-Type": "application/json" },
        body: method === "GET"
            ? undefined
            : isForm
                ? body
                : JSON.stringify(body)
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Request failed");
    }

    return data;
}

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[char]));
}

// ==============================
// DASHBOARD RENDERING
// ==============================

function renderList(items) {
    if (!Array.isArray(items) || items.length === 0) {
        return "<p>No information identified.</p>";
    }

    return `<ul>${items.map(item =>
        `<li>${escapeHtml(typeof item === "string"
            ? item
            : JSON.stringify(item))}</li>`
    ).join("")}</ul>`;
}

function renderSkills(items) {
    if (!Array.isArray(items) || items.length === 0) {
        return "<p>No skills identified.</p>";
    }

    return `
        <div class="skill-list">
            ${items.map(skill =>
                `<span class="skill-tag">${escapeHtml(skill)}</span>`
            ).join("")}
        </div>
    `;
}

function renderProjects(items) {
    if (!Array.isArray(items) || items.length === 0) {
        return "<p>No projects identified.</p>";
    }

    return items.map(project => {
        if (typeof project === "string") {
            return `<p>${escapeHtml(project)}</p>`;
        }

        return `
            <div class="project-item">
                <h4>${escapeHtml(project.title || "Project")}</h4>
                <p>${escapeHtml(project.description || "")}</p>
            </div>
        `;
    }).join("");
}

function renderProfile(profile) {
    $("candidateProfile").innerHTML = `
        <div class="profile-name">
            ${escapeHtml(profile.name || "Candidate")}
        </div>
        <p>Education: ${escapeHtml(
            profile.education?.[0] || "Not identified"
        )}</p>
        <p>Experience: ${
            profile.experience?.length || 0
        } entries identified</p>
        <p>Certifications: ${
            profile.certifications?.length || 0
        } identified</p>
    `;

    $("technicalSkills").innerHTML =
        renderSkills(profile.technical_skills);

    $("softSkills").innerHTML =
        renderSkills(profile.soft_skills);

    $("educationDetails").innerHTML =
        renderList(profile.education);

    $("projectsExperience").innerHTML = `
        <h4>Projects</h4>
        ${renderProjects(profile.projects)}

        <h4>Experience</h4>
        ${renderList(profile.experience)}

        <h4>Certifications</h4>
        ${renderList(profile.certifications)}

        <h4>Achievements</h4>
        ${renderList(profile.achievements)}
    `;
}

function renderAnalysis(result) {
    const profile = result.candidate_profile || {};
    const feedback = result.resume_feedback || {};

    renderProfile(profile);

    $("resumeStrengths").innerHTML =
        renderList(feedback.strengths);

    $("resumeWeaknesses").innerHTML =
        renderList(feedback.weaknesses);

    $("resumeImprovements").innerHTML =
        renderList(feedback.improvements);

    $("improvedSummary").innerHTML = `
        <div class="summary-box">
            ${escapeHtml(
                feedback.improved_professional_summary ||
                feedback.professional_summary ||
                "No improved summary generated."
            )}
        </div>
    `;

    $("analysisResults").hidden = false;
}

// ==============================
// RESUME ANALYSIS
// ==============================

async function analyseResume() {
    if (!resumeId) {
        return toast("Upload your resume first.");
    }

    const button = $("analyseResumeBtn");

    button.disabled = true;
    button.textContent = "Analysing...";

    $("analysisDashboard").hidden = false;
    $("analysisResults").hidden = true;

    try {
        const formData = new FormData();
        formData.append("resume_id", resumeId);

        const result = await api(
            "/api/resume/analyse",
            formData
        );

        renderAnalysis(result);

        toast("Resume analysis completed!");

        addMessage(
            "Your resume analysis is ready! Check the Resume Intelligence Dashboard."
        );

    } catch (error) {
        toast(error.message);
        addMessage("Resume analysis failed: " + error.message);
    } finally {
        button.disabled = false;
        button.textContent = "Analyse Resume →";
    }
}

$("analyseResumeBtn").addEventListener("click", analyseResume);

// ==============================
// PDF UPLOAD
// ==============================

$("resumeFile").addEventListener("change", async event => {
    const file = event.target.files[0];

    if (!file) return;

    $("fileName").textContent = "Uploading " + file.name;

    const formData = new FormData();
    formData.append("file", file);

    try {
        const data = await api("/api/resume/upload", formData);

        resumeId = data.resume_id;

        $("fileName").textContent = file.name;

        $("resumeState").innerHTML = `
            <div class="file-icon">PDF</div>
            <div>
                <b>${escapeHtml(file.name)}</b>
                <small>${data.characters.toLocaleString()} characters extracted</small>
            </div>
        `;

        $("analysisDashboard").hidden = false;
        $("analysisResults").hidden = true;

        addMessage(
            `I've received ${file.name} and extracted ${data.characters} characters. You can now analyse your resume.`,
            "assistant"
        );

        toast("Resume uploaded successfully!");

    } catch (error) {
        $("fileName").textContent = "Upload failed";
        toast(error.message);
    }
});

// ==============================
// AI CHAT
// ==============================

async function send() {
    const message = $("chatInput").value.trim();

    if (!message) return;

    $("chatInput").value = "";

    addMessage(message, "user");

    try {
        const data = await api("/api/chat", {
            message,
            resume_id: resumeId,
            job_description: $("jobInput").value
        });

        addMessage(data.reply);

    } catch (error) {
        addMessage(error.message);
    }
}

$("sendBtn").onclick = send;

$("chatInput").addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        $("sendBtn").click();
    }
});

// ==============================
// JOB MATCHING
// ==============================

$("matchBtn").onclick = async () => {
    if (!resumeId) {
        return toast("Upload a resume first.");
    }

    const jobDescription = $("jobInput").value.trim();

    if (jobDescription.length < 30) {
        return toast("Paste a fuller job description first.");
    }

    addMessage(
        "Analyse my resume against this job description.",
        "user"
    );

    try {
        const data = await api("/api/job/match", {
            resume_id: resumeId,
            job_description: jobDescription
        });

        addMessage(
            `JOB MATCH ANALYSIS

Matching skills:
• ${(data.matching_skills || []).join("\n• ") || "None identified"}

Missing or unclear skills:
• ${(data.missing_or_unclear_skills || []).join("\n• ") || "None identified"}

Relevant resume evidence:
• ${(data.relevant_evidence || []).join("\n• ") || "None identified"}

Recommendations:
• ${(data.recommendations || []).join("\n• ") || "No recommendations"}

${data.summary || data.note || ""}`
        );

    } catch (error) {
        addMessage(error.message);
    }
};

// ==============================
// MOCK INTERVIEW
// ==============================

$("startInterviewBtn").onclick = startInterview;

async function startInterview() {
    if (!resumeId) {
        return toast("Upload a resume first.");
    }

    const jobDescription = $("jobInput").value.trim();

    if (jobDescription.length < 30) {
        return toast("Add the target job description first.");
    }

    const role = $("roleInput").value.trim() || "Target role";

    try {
        const data = await api("/api/interview/start", {
            resume_id: resumeId,
            job_description: jobDescription,
            role,
            question_count: 6
        });

        interviewId = data.interview_id;
        currentQuestion = data.question;

        addMessage(
            "Let's begin your mock interview. Answer each question as you would in a real interview."
        );

        addMessage("INTERVIEW QUESTION 1\n" + currentQuestion);

        $("chatInput").placeholder =
            "Type your interview answer here...";

        $("sendBtn").onclick = submitAnswer;

        toast("Interview started!");

    } catch (error) {
        toast(error.message);
    }
}

async function submitAnswer() {
    const answer = $("chatInput").value.trim();

    if (!answer) return;

    $("chatInput").value = "";

    addMessage(answer, "user");

    try {
        const data = await api("/api/interview/answer", {
            interview_id: interviewId,
            answer
        });

        const evaluation = data.evaluation;

        addMessage(
            `ANSWER FEEDBACK — ${evaluation.score}/100

${evaluation.feedback || ""}

Strengths:
• ${(evaluation.strengths || []).join("\n• ")}

Improvements:
• ${(evaluation.improvements || []).join("\n• ")}`
        );

        if (data.done) {
            addMessage(
                "You've completed the interview! Generating your final report..."
            );

            const report = await api(
                `/api/interview/${interviewId}/report`,
                null,
                "GET"
            );

            addMessage(
                `FINAL INTERVIEW REPORT

Overall performance: ${report.overall_score}/100

Readiness: ${report.readiness_band}

Strengths:
• ${(report.strengths || []).join("\n• ")}

Improvement areas:
• ${(report.improvement_areas || []).join("\n• ")}

${report.summary}

Hiring probability is not estimated. A mock interview cannot reliably predict whether an employer will hire you.`
            );

            $("chatInput").placeholder =
                "Ask a follow-up question...";

            $("sendBtn").onclick = send;

            interviewId = null;

        } else {
            addMessage(
                `INTERVIEW QUESTION ${data.progress + 1}\n${data.next_question}`
            );
        }

    } catch (error) {
        addMessage(error.message);
    }
}

// ==============================
// NEW CONVERSATION
// ==============================

$("newChat").onclick = () => {
    $("messages").innerHTML = "";

    resumeId = null;
    interviewId = null;
    currentQuestion = null;

    $("fileName").textContent = "No resume uploaded";

    $("resumeState").innerHTML = `
        <div class="file-icon">PDF</div>
        <div>
            <b>No resume yet</b>
            <small>Upload a PDF to begin</small>
        </div>
    `;

    $("resumeFile").value = "";

    $("analysisDashboard").hidden = true;
    $("analysisResults").hidden = true;

    $("sendBtn").onclick = send;

    $("chatInput").placeholder =
        "Ask about your resume or career...";

    addMessage("New conversation started. Upload a resume to get going.");
};

// ==============================
// SIDEBAR NAVIGATION
// ==============================

document.querySelectorAll(".nav-item").forEach(button => {
    button.onclick = () => {

        document.querySelectorAll(".nav-item")
            .forEach(item => item.classList.remove("active"));

        button.classList.add("active");

        if (button.dataset.view === "interview") {
            startInterview();

        } else if (button.dataset.view === "analysis") {

            if (!resumeId) {
                toast("Upload a resume first.");
                return;
            }

            $("analysisDashboard").hidden = false;
            analyseResume();

        } else {
            $("analysisDashboard").hidden = true;
        }
    };
});
