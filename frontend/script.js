const $ = id => document.getElementById(id);
let resumeId = null, interviewId = null, currentQuestion = null;
function toast(msg){const t=$("toast");t.textContent=msg;t.classList.add("show");setTimeout(()=>t.classList.remove("show"),2800)}
function addMessage(text,who="assistant"){const row=document.createElement("div");row.className=`message ${who}`;if(who==="assistant"){const av=document.createElement("div");av.className="bot-avatar";av.textContent="✦";row.append(av)}const b=document.createElement("div");b.className="bubble";b.textContent=text;row.append(b);$("messages").append(row);$("messages").scrollTop=$("messages").scrollHeight}
async function api(url,body,method="POST"){const r=await fetch(url,{method,headers:body instanceof FormData?{}:{"Content-Type":"application/json"},body:method==="GET"?undefined:body instanceof FormData?body:JSON.stringify(body)});const d=await r.json();if(!r.ok)throw new Error(d.detail||"Request failed");return d}
$("resumeFile").addEventListener("change",async e=>{const f=e.target.files[0];if(!f)return;$("fileName").textContent="Uploading "+f.name;const fd=new FormData();fd.append("file",f);try{const d=await api("/api/resume/upload",fd);resumeId=d.resume_id;$("fileName").textContent=f.name;$("resumeState").innerHTML=`<div class="file-icon">PDF</div><div><b>${escapeHtml(f.name)}</b><small>${d.characters.toLocaleString()} characters extracted</small></div>`;addMessage(`I've received ${f.name} and extracted ${d.characters} characters. Tell me what you'd like to explore, or analyse the resume.`, "assistant");toast("Resume uploaded successfully")}catch(err){$("fileName").textContent="Upload failed";toast(err.message)}});
function escapeHtml(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
async function send(){const msg=$("chatInput").value.trim();if(!msg)return;$("chatInput").value="";addMessage(msg,"user");try{const d=await api("/api/chat",{message:msg,resume_id:resumeId,job_description:$("jobInput").value});addMessage(d.reply)}catch(e){addMessage(e.message)}}
$("sendBtn").onclick=send;$("chatInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}});
$("matchBtn").onclick=async()=>{if(!resumeId)return toast("Upload a resume first");const jd=$("jobInput").value.trim();if(jd.length<30)return toast("Paste a fuller job description first");addMessage("Analyse my resume against this job description.","user");try{const d=await api("/api/job/match",{resume_id:resumeId,job_description:jd});addMessage(`JOB MATCH: ${d.match_score}/100\n\nMatching skills:\n• ${(d.matching_skills||[]).join("\n• ")||"None identified"}\n\nMissing or unclear:\n• ${(d.missing_or_unclear_skills||[]).join("\n• ")||"None identified"}\n\nRecommendations:\n• ${(d.recommendations||[]).join("\n• ")||"No recommendations"}\n\n${d.note||""}`)}catch(e){addMessage(e.message)}};
$("startInterviewBtn").onclick=startInterview;
async function startInterview(){if(!resumeId)return toast("Upload a resume first");const jd=$("jobInput").value.trim();if(jd.length<30)return toast("Add the target job description first");const role=$("roleInput").value.trim()||"Target role";try{const d=await api("/api/interview/start",{resume_id:resumeId,job_description:jd,role,question_count:6});interviewId=d.interview_id;currentQuestion=d.question;addMessage("Let's begin your mock interview. Answer each question as you would in a real interview. You can take your time.","assistant");addMessage("INTERVIEW QUESTION 1\n"+currentQuestion);$("chatInput").placeholder="Type your interview answer here...";$("sendBtn").onclick=submitAnswer;toast("Interview started")}catch(e){toast(e.message)}}
async function submitAnswer(){const answer=$("chatInput").value.trim();if(!answer)return;$("chatInput").value="";addMessage(answer,"user");try{const d=await api("/api/interview/answer",{interview_id:interviewId,answer});const v=d.evaluation;addMessage(`ANSWER FEEDBACK — ${v.score}/100\n${v.feedback||""}\n\nStrengths:\n• ${(v.strengths||[]).join("\n• ")}\n\nImprove:\n• ${(v.improvements||[]).join("\n• ")}`);if(d.done){addMessage("You've completed the interview! Generating your final report...");const report=await api(`/api/interview/${interviewId}/report`,null,"GET");addMessage(`FINAL INTERVIEW REPORT\n\nOverall performance: ${report.overall_score}/100\nReadiness: ${report.readiness_band}\n\nStrengths:\n• ${(report.strengths||[]).join("\n• ")}\n\nImprovement areas:\n• ${(report.improvement_areas||[]).join("\n• ")}\n\n${report.summary}\n\nHiring probability: Not estimated. A mock interview score cannot reliably predict whether an employer will hire you.`);$("chatInput").placeholder="Ask a follow-up question...";$("sendBtn").onclick=send;interviewId=null}else{addMessage(`INTERVIEW QUESTION ${d.progress+1}\n${d.next_question}`)}}catch(e){addMessage(e.message)}}
$("newChat").onclick=()=>{ $("messages").innerHTML="";resumeId=null;interviewId=null;$("fileName").textContent="No resume uploaded";$("resumeState").innerHTML='<div class="file-icon">PDF</div><div><b>No resume yet</b><small>Upload a PDF to begin</small></div>';$("sendBtn").onclick=send;$("chatInput").placeholder="Ask about your resume or career...";addMessage("New conversation started. Upload a resume to get going.")};
document.querySelectorAll(".nav-item").forEach(b => {
    b.onclick = () => {
        document.querySelectorAll(".nav-item").forEach(x =>
            x.classList.remove("active")
        );

        b.classList.add("active");

        if (b.dataset.view === "interview") {
            startInterview();
        }
        else if (b.dataset.view === "analysis") {
            $("chatInput").value = "Please analyse my uploaded resume in detail.";
            send();
        }
        else if (b.dataset.view === "mock-test") {
            startMockTest();
        }
    };
});

let mockTestId = null;
let mockTestTimer = null;
let mockTestSeconds = 0;



async function startMockTest() {
    if (!resumeId) {
        return toast("Upload your resume first");
    }

    const difficulty = prompt(
        "Choose difficulty: Easy, Medium, or Hard",
        "Medium"
    );

    if (!difficulty) return;

    const level = difficulty.trim().toLowerCase();

    if (!["easy", "medium", "hard"].includes(level)) {
        return toast("Choose Easy, Medium, or Hard");
    }

    try {
        toast("Generating your 30-question mock test...");

        const data = await api("/api/mock-test/start", {
            resume_id: resumeId,
            difficulty: level
        });

        mockTestId = data.test_id;
        mockTestSeconds = data.duration_minutes * 60;

        $("messages").innerHTML = "";

        const container = document.createElement("div");
        container.id = "mockTestArea";

        container.innerHTML = `
            <div class="bubble mock-test-header">
                <h2>ResumeIQ AI Assessment</h2>
                <p>${data.difficulty} Level · 30 Questions</p>

                <h2 id="mockTimer">Time remaining: --:--</h2>

                <div style="background:#ddd;height:9px;border-radius:10px;overflow:hidden">
                    <div id="mockProgress"
                        style="height:100%;width:0%;background:#eab308;transition:width .3s">
                    </div>
                </div>

                <p id="mockProgressText">0 of 30 answered</p>

                <div id="mockNavigation"
                    style="display:flex;flex-wrap:wrap;gap:8px;margin:20px 0">
                </div>

                <div id="mockQuestions"></div>

                <button id="submitMockTest" class="primary-btn">
                    Submit Test
                </button>
            </div>
        `;

        $("messages").append(container);

document.body.classList.add("mock-test-active");

// Expand the main content area
const content = document.querySelector(".content");
const leftColumn = document.querySelector(".left-column");
const chatPanel = document.querySelector(".chat-panel");
const rightRail = document.querySelector(".right-rail");
const welcome = document.querySelector(".welcome");

if (content) {
    content.style.setProperty("display", "block", "important");
    content.style.setProperty("max-width", "none", "important");
    content.style.setProperty("padding", "20px", "important");
}

if (leftColumn) {
    leftColumn.style.setProperty("width", "100%", "important");
}

if (rightRail) {
    rightRail.style.setProperty("display", "none", "important");
}

if (welcome) {
    welcome.style.setProperty("display", "none", "important");
}

if (chatPanel) {
    chatPanel.style.setProperty("height", "calc(100vh - 130px)", "important");
    chatPanel.style.setProperty("min-height", "600px", "important");
    chatPanel.style.setProperty("width", "100%", "important");
}

container.style.width = "100%";
container.style.maxWidth = "1400px";
container.style.margin = "0 auto";

        const questionArea = $("mockQuestions");
        const navigation = $("mockNavigation");

        data.questions.forEach((q, index) => {
            const section = document.createElement("div");

            section.id = `mock-question-${q.id}`;
            section.className = "mock-question-card";
            section.style.cssText =
                "margin:25px 0;padding:20px;border:1px solid #ddd;border-radius:12px";

            let content = `
                <p>QUESTION ${index + 1} / 30</p>
                <h3>${escapeHtml(q.question)}</h3>
                <p><b>${q.type.toUpperCase()}</b></p>
            `;

            if (q.type === "mcq") {
                content += q.options.map(option => `
                    <label style="display:block;margin:12px 0;cursor:pointer">
                        <input type="radio"
                            name="question-${q.id}"
                            value="${escapeHtml(option)}">
                        ${escapeHtml(option)}
                    </label>
                `).join("");
            } else {
                content += `
                    <textarea
                        data-question="${q.id}"
                        placeholder="Write your answer here..."
                        rows="5"
                        style="width:100%;margin-top:10px">
                    </textarea>
                `;
            }

            section.innerHTML = content;
            questionArea.append(section);

            const navButton = document.createElement("button");

            navButton.textContent = index + 1;
            navButton.type = "button";
            navButton.dataset.question = q.id;
            navButton.style.cssText =
                "width:38px;height:38px;border-radius:8px;border:1px solid #aaa;cursor:pointer";

            navButton.onclick = () => {
                section.scrollIntoView({
                    behavior: "smooth",
                    block: "center"
                });
            };

            navigation.append(navButton);
        });

        function updateMockProgress() {
            const answered = new Set();

            document.querySelectorAll(
                '#mockQuestions input[type="radio"]:checked'
            ).forEach(input => {
                answered.add(input.name.replace("question-", ""));
            });

            document.querySelectorAll(
                "#mockQuestions textarea"
            ).forEach(input => {
                if (input.value.trim()) {
                    answered.add(input.dataset.question);
                }
            });

            const count = answered.size;

            $("mockProgress").style.width =
                `${(count / 30) * 100}%`;

            $("mockProgressText").textContent =
                `${count} of 30 questions answered`;

            navigation.querySelectorAll("button").forEach(button => {
                const isAnswered = answered.has(button.dataset.question);

                button.style.background = isAnswered ? "#16a34a" : "";
                button.style.color = isAnswered ? "white" : "";
            });
        }

        questionArea.addEventListener("change", updateMockProgress);
        questionArea.addEventListener("input", updateMockProgress);

        $("submitMockTest").onclick = submitMockTest;

        startMockTimer();

        toast("Mock test started!");

    } catch (error) {
        toast(error.message);
    }
}


function startMockTimer() {
    clearInterval(mockTestTimer);

    const timer = $("mockTimer");

    function updateTimer() {
        const minutes = Math.floor(mockTestSeconds / 60);
        const seconds = mockTestSeconds % 60;

        timer.textContent =
            `Time remaining: ${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;

        if (mockTestSeconds <= 300) {
            timer.style.color = "#dc2626";
        }

        if (mockTestSeconds <= 0) {
            clearInterval(mockTestTimer);
            submitMockTest();
        }
    }

    updateTimer();

    mockTestTimer = setInterval(() => {
        mockTestSeconds--;
        updateTimer();
    }, 1000);
}


async function submitMockTest() {
    if (!mockTestId) return;

    clearInterval(mockTestTimer);

    const answers = {};

    document.querySelectorAll(
        '#mockQuestions input[type="radio"]:checked'
    ).forEach(input => {
        answers[input.name.replace("question-", "")] = input.value;
    });

    document.querySelectorAll(
        "#mockQuestions textarea"
    ).forEach(input => {
        answers[input.dataset.question] = input.value;
    });

    $("submitMockTest").disabled = true;
    $("submitMockTest").textContent = "Evaluating answers...";

    try {
        const result = await api("/api/mock-test/submit", {
            test_id: mockTestId,
            answers
        });

        $("mockTestArea").innerHTML = `
            <div class="bubble">
                <h2>Assessment Completed!</h2>
                <h1 style="font-size:55px">${result.score}%</h1>
                <p>Overall Score</p>

                <hr>

                <h3>Performance Summary</h3>
                <p>Correct MCQs: ${result.mcq_correct} / 18</p>
                <p>Difficulty: ${result.difficulty}</p>

                <h3>Question-wise Feedback</h3>
                <div id="mockResults"></div>
            </div>
        `;

        const resultsArea = $("mockResults");

        result.results.forEach(item => {
            const div = document.createElement("div");

            div.style.cssText =
                "margin:15px 0;padding:15px;border:1px solid #ddd;border-radius:10px";

            div.innerHTML = `
                <b>Question ${item.id} — ${item.score}%</b>
                <p>${escapeHtml(item.question)}</p>
                <p>${escapeHtml(item.feedback || "No feedback available.")}</p>
            `;

            resultsArea.append(div);
        });

        mockTestId = null;

        toast("Mock test evaluated successfully!");

    } catch (error) {
        toast(error.message);
        $("submitMockTest").disabled = false;
        $("submitMockTest").textContent = "Submit Test";
    }
}
