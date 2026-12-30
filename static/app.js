/* 홍이 화면 동작
   순서: 1. 설정 → 2. 도우미 → 3. 부품 → 4. 화면 전환 → 5. 질문 보내기 → 6. 맞춤 혜택 → 7. 버튼 연결 */

// ─────────────────────────────────────────────
// 1. 설정
// ─────────────────────────────────────────────
// true: 예시 답변(mock.js) 사용 / false: 실제 서버(/api/chat, /api/recommend) 사용
const USE_MOCK = false;

const BOT_NAME = "홍이";
const PLACEHOLDER = "혜택에 대해 물어보세요";
const CATEGORY = { "교내_장학": "장학금", "교내_비교과": "비교과", "교내_복지": "복지" };

const $ = (id) => document.getElementById(id);
const screens = { home: $("home"), chat: $("chat"), detail: $("detail"), profile: $("profile") };
let sessionId = null;      // 대화 번호. 서버가 준 값을 다음 질문에 다시 보낸다.
let waiting = false;       // 답변을 기다리는 중인지
let conversation = 0;      // 새 대화를 시작하면 1 커진다. 늦게 온 이전 답변을 버리는 데 쓴다.
let chatScroll = 0;
let recommendCount = 0;    // 맞춤 혜택을 요청한 횟수. 늦게 온 이전 결과를 버리는 데 쓴다.
let profileFrom = "home";  // 내 정보를 열기 전에 보던 화면

// ─────────────────────────────────────────────
// 2. 도우미
// ─────────────────────────────────────────────
// 서버가 보낸 글자가 HTML로 실행되지 않게 바꾼다.
function safe(value) {
  const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  return String(value ?? "").replace(/[&<>"']/g, (c) => map[c]);
}

function safeUrl(url) {
  return /^https?:\/\//.test(url) ? safe(url) : "#";
}

// 답변의 **굵게**, - 목록, 줄바꿈만 화면에 맞게 바꾼다.
function formatAnswer(text) {
  let html = "";
  let list = "";
  const closeList = () => { if (list) html += `<ul>${list}</ul>`; list = ""; };
  for (const raw of String(text ?? "").split("\n")) {
    const line = safe(raw.trim()).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    if (/^[-*] /.test(line)) list += `<li>${line.slice(2)}</li>`;
    else { closeList(); if (line) html += `<p>${line}</p>`; }
  }
  closeList();
  return html;
}

const won = (n) => `${Number(n).toLocaleString("ko-KR")}원`;
const day = (d) => safe(d).replaceAll("-", ".");
const ddayText = (n) => (n === 0 ? "오늘 마감" : `D-${n}`);

function period(start, end) {
  if (!start && !end) return "";
  return !end || start === end ? day(start || end) : `${day(start)}~${day(end)}`;
}

function element(html) {
  const box = document.createElement("template");
  box.innerHTML = html.trim();
  return box.content.firstElementChild;
}

// PC에서는 마우스 휠로도 카드를 옆으로 넘긴다. 끝까지 넘기면 화면이 위아래로 움직인다.
function slideByWheel(box) {
  box.addEventListener("wheel", (event) => {
    const before = box.scrollLeft;
    if (Math.abs(event.deltaY) > Math.abs(event.deltaX)) box.scrollLeft += event.deltaY;
    if (box.scrollLeft !== before) event.preventDefault();
  }, { passive: false });
}

// ─────────────────────────────────────────────
// 3. 부품: 데이터를 받아 카드 모양으로 만든다
// ─────────────────────────────────────────────
function statusBadge(card, dday) {
  if (card.status === "closed") return `<span class="badge badge-closed">마감</span>`;
  if (card.status === "always") return `<span class="badge badge-always">상시</span>`;
  if (card.status === "check_required") return `<span class="badge badge-check">원문 확인 필요</span>`;
  return `<span class="badge badge-open">${dday ? ddayText(dday.d_day) : "신청 가능"}</span>`;
}

function deadlineText(card) {
  if (card.status === "open") return `${day(card.deadline)}까지`;
  if (card.status === "closed") return `${day(card.deadline)} 마감`;
  return card.status === "always" ? "상시" : "마감일은 원문에서 확인하세요";
}

// 세종 지원 여부가 불확실한 공지에 붙는 안내
function sejongNote(card) {
  const text = [card.target, card.benefit, card.how_to_apply, card.note].join(" ");
  const found = text.match(/세종 지원[^.]*여부 원문 확인 필요/);
  return found ? `<p class="check-note">${safe(found[0])}</p>` : "";
}

function benefitCard(card, dday) {
  const node = element(`
    <button type="button" class="card ${card.status === "closed" ? "is-closed" : ""}">
      <span class="card-top">
        <span class="card-label">${safe(CATEGORY[card.category] || card.category)}</span>
        <span class="card-info">
          ${statusBadge(card, dday)}
          <svg class="card-open" viewBox="0 0 24 24" role="img" aria-label="자세히 보기"><path d="M7 7h10v10"/><path d="M7 17 17 7"/></svg>
        </span>
      </span>
      <span class="card-title">${safe(card.title)}</span>
      <span class="card-summary card-clamp">${safe(card.benefit)}</span>
      <span class="card-date">${deadlineText(card)}</span>
      ${sejongNote(card).replaceAll("<p", "<span").replaceAll("</p>", "</span>")}
    </button>`);
  node.addEventListener("click", () => openDetail(card, dday));
  return node;
}

// 지난 공지로 예상한 혜택. 지금 신청할 수 있는 카드와 헷갈리지 않게 작은 카드로 옆에 늘어놓는다.
function upcomingList(items) {
  const node = element(`
    <section class="upcoming">
      <h2>곧 열릴 수 있는 혜택</h2>
      <p>지난 일정으로 예상한 시기예요. 확정된 일정이 아니에요.</p>
      <div class="upcoming-cards"></div>
    </section>`);
  const box = node.querySelector(".upcoming-cards");
  for (const { card, expected_month } of items) {
    const button = element(`
      <button type="button" class="card">
        <span class="card-top">
          <span class="card-label">${safe(CATEGORY[card.category] || card.category)}</span>
          <span class="badge badge-check">${safe(expected_month)}월쯤 예상</span>
        </span>
        <span class="card-title card-clamp">${safe(card.title)}</span>
        <span class="card-summary card-clamp">${safe(card.benefit)}</span>
        <span class="card-date">지난 마감 ${day(card.deadline)}</span>
        ${sejongNote(card).replaceAll("<p", "<span").replaceAll("</p>", "</span>")}
      </button>`);
    button.addEventListener("click", () => openDetail(card));
    box.append(button);
  }
  slideByWheel(box);
  return node;
}

function costCard(card) {
  // null은 "확인 안 됨", 0은 "지원 없음"이다.
  const unknown = card.school_support === null && card.government_support === null;
  const support = (n) => (n === null ? "확인 안 됨" : n === 0 ? "지원 없음" : `-${won(n)}`);
  return element(`
    <section class="card">
      <span class="card-title">${safe(card.item_name)}</span>
      <span class="card-label">${unknown ? "정식 응시료" : "예상 실부담액"}</span>
      <span class="price">${won(unknown ? card.official_fee : card.out_of_pocket)}</span>
      ${card.condition ? `<span class="card-text">${safe(card.condition)}</span>` : ""}
      <div class="price-rows">
        ${unknown ? "" : `<div><span>정식 응시료</span><span>${won(card.official_fee)}</span></div>`}
        <div><span>교내 지원</span><span>${support(card.school_support)}</span></div>
        <div><span>정부 지원</span><span>${support(card.government_support)}</span></div>
      </div>
    </section>`);
}

function examCard(card) {
  const rounds = card.rounds.map((r) => {
    const rows = [
      ["접수", r.registration_periods.map((p) => period(p.start, p.end)).join("<br>")],
      ["시험", period(r.exam_start, r.exam_end)],
      ["발표", r.result_date ? day(r.result_date) : ""],
    ].filter((row) => row[1]);
    return `
      <div class="round">
        <span class="card-top">
          <strong>${safe(r.round)} ${safe(r.stage)}</strong>
          ${r.d_day === null
            ? `<span class="badge badge-closed">접수 마감</span>`
            : `<span class="badge badge-open">접수 ${ddayText(r.d_day)}</span>`}
        </span>
        <dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>
      </div>`;
  }).join("");
  const guide = {
    always: "상시로 치르는 시험이에요. 날짜는 공식 사이트에서 확인하세요.",
    check_required: "일정이 확인되지 않았어요. 공식 사이트에서 확인하세요.",
  }[card.schedule_status];
  return element(`
    <section class="card">
      <span class="card-title">${safe(card.name)} 시험 일정</span>
      ${guide ? `<span class="card-text">${guide}</span>` : rounds}
      <a class="card-more" href="${safeUrl(card.source_url)}" target="_blank" rel="noopener">공식 사이트에서 확인</a>
    </section>`);
}

function sourceList(sources) {
  const links = sources.map((s) =>
    `<a href="${safeUrl(s.url)}" target="_blank" rel="noopener">${safe(s.label.replace(" RAG", ""))} ${safe(s.title)}</a>`).join("");
  return element(`<details class="sources"><summary>답변 근거</summary>${links}</details>`);
}

function actionButton(label, onClick) {
  const node = element(`<button type="button" class="action">${safe(label)}</button>`);
  node.addEventListener("click", onClick);
  return node;
}

// 답변 하나를 위에서부터 순서대로 쌓는다. 빈 목록은 아무것도 만들지 않는다.
function showAnswer(reply, data) {
  reply.replaceChildren(element(`<div class="answer">${formatAnswer(data.answer)}</div>`));
  for (const card of data.benefit_cards) {
    reply.append(benefitCard(card, data.dday_badges.find((b) => b.benefit_id === card.id)));
  }
  if (data.upcoming_benefits?.length) reply.append(upcomingList(data.upcoming_benefits));
  data.cost_cards.forEach((card) => reply.append(costCard(card)));
  data.exam_cards.forEach((card) => reply.append(examCard(card)));
  if (data.chart_image) {
    const src = /^(https?:|data:image\/)/.test(data.chart_image)
      ? data.chart_image : `data:image/png;base64,${data.chart_image}`;
    reply.append(element(`<img class="card" alt="비교 차트" src="${safe(src)}">`));
  }
  if (data.sources.length) reply.append(sourceList(data.sources));
  if (data.quick_actions.length) {
    const box = element(`<div class="action-list"></div>`);
    data.quick_actions.forEach((a) => box.append(actionButton(a.label, () => ask(a.prompt))));
    reply.append(box);
  }
}

// ─────────────────────────────────────────────
// 4. 화면 전환
// ─────────────────────────────────────────────
function show(name) {
  if (!screens.chat.hidden) chatScroll = screens.chat.scrollTop;
  for (const key in screens) screens[key].hidden = key !== name;
  if (name === "chat") screens.chat.scrollTop = chatScroll;
  if (name === "detail") screens.detail.scrollTop = 0;
}

// 휴대폰의 뒤로 가기 버튼도 똑같이 동작하도록 이동 기록을 남긴다.
function go(name) {
  if (history.state?.screen !== name) history.pushState({ screen: name }, "");
  show(name);
}

function openDetail(card, dday) {
  // 공지 목록으로 연결되는 링크는 그렇다고 알려준다.
  const isList = card.source_url.endsWith("/notice-undergrad.do");
  const info = (title, text) => (text ? `<section class="info"><h2>${title}</h2><p>${safe(text)}</p></section>` : "");
  screens.detail.innerHTML = `
    <div class="card-top">
      <span class="card-label">${safe(CATEGORY[card.category] || card.category)}</span>
      ${statusBadge(card, dday)}
    </div>
    <h1>${safe(card.title)}</h1>
    ${sejongNote(card)}
    ${info("지원 대상", card.target)}
    ${info("혜택", card.benefit)}
    ${info("신청 기한", deadlineText(card))}
    ${info("신청 방법", card.how_to_apply)}
    ${info("참고", card.note.replace(/\s*공지 목록 번호: \d+\.?/, ""))}
    <a class="primary" href="${safeUrl(card.source_url)}" target="_blank" rel="noopener">${isList ? "공지 목록에서 확인" : "공지 원문 보기"}</a>
    ${isList ? `<p class="small">목록에서 "${safe(card.title)}" 공지를 찾아주세요.</p>` : ""}
    <p class="small">${day(card.updated_at)}에 확인한 정보예요. 최신 내용은 원문에서 확인하세요.</p>`;
  go("detail");
}

// ─────────────────────────────────────────────
// 5. 질문 보내기
// ─────────────────────────────────────────────
async function requestAnswer(message) {
  if (USE_MOCK) return mockAnswer(message);
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    // 내 정보가 있으면 학과도 보낸다. 자격증 버튼을 전공에 맞게 보여 주는 데 쓴다.
    body: JSON.stringify({ session_id: sessionId, message, department: readProfile()?.department }),
  });
  if (!response.ok) throw new Error(`서버 오류 ${response.status}`);
  return response.json();
}

function setWaiting(on) {
  waiting = on;
  $("send").disabled = on;
  $("message").readOnly = on;
  $("message").placeholder = on ? `${BOT_NAME}가 혜택을 찾고 있어요` : PLACEHOLDER;
  document.querySelectorAll(".chat .action").forEach((b) => { b.disabled = on; });
}

function ask(text) {
  const message = text.trim();
  if (!message || waiting) return;

  // 메인에서 물어보면 새 대화를 시작한다.
  if (!screens.home.hidden) {
    screens.chat.replaceChildren();
    sessionId = null;
    conversation += 1;
  }
  go("chat");

  const turn = element(`<section class="turn"><p class="question">${safe(message)}</p><div class="reply"></div></section>`);
  screens.chat.append(turn);
  load(turn, message);
}

async function load(turn, message) {
  const reply = turn.querySelector(".reply");
  const mine = conversation;
  reply.replaceChildren(element(`<div class="loading" role="status" aria-label="답변을 찾고 있어요"><i></i><i></i><i></i></div>`));
  setWaiting(true);
  turn.scrollIntoView({ block: "start" });
  try {
    const data = await requestAnswer(message);
    if (mine !== conversation) return;
    sessionId = data.session_id;
    showAnswer(reply, data);
  } catch (error) {
    if (mine !== conversation) return;
    console.error(error);
    reply.replaceChildren(
      element(`<p>답변을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.</p>`),
      actionButton("다시 시도", () => { if (!waiting) load(turn, message); }),
    );
  }
  setWaiting(false);
  if (!screens.chat.hidden) turn.scrollIntoView({ block: "start" });
}

// ─────────────────────────────────────────────
// 6. 맞춤 혜택: 메뉴에서 내 정보를 고르면 홍이가 먼저 말을 건다
// ─────────────────────────────────────────────
const TIP_TIME = 5000;     // 메뉴 안내를 보여줄 시간 (5초). 바꾸면 style.css의 .menu-tip도 고친다
const HELLO_NEXT = $("hello-next").innerHTML;  // 내 정보가 없을 때의 인사말

// 내 정보는 서버가 아니라 이 브라우저에만 저장한다.
function readProfile() {
  try { return JSON.parse(localStorage.getItem("profile")); } catch { return null; }
}

async function requestRecommend(profile) {
  if (USE_MOCK) return mockRecommend(profile);
  const response = await fetch("/api/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
  if (!response.ok) throw new Error(`서버 오류 ${response.status}`);
  return response.json();
}

function forYouCard(item, dday) {
  const { card, reason } = item;
  const node = element(`
    <button type="button" class="card">
      <span class="card-top">
        <span class="card-label">${safe(CATEGORY[card.category] || card.category)}</span>
        <span class="card-info">
          ${statusBadge(card, dday)}
          <svg class="card-open" viewBox="0 0 24 24" role="img" aria-label="자세히 보기"><path d="M7 7h10v10"/><path d="M7 17 17 7"/></svg>
        </span>
      </span>
      <span class="card-title card-clamp">${safe(card.title)}</span>
      <span class="card-summary card-clamp">${safe(reason)}</span>
      <span class="card-date">${day(card.deadline)} 마감</span>
      ${sejongNote(card).replaceAll("<p", "<span").replaceAll("</p>", "</span>")}
    </button>`);
  node.addEventListener("click", () => openDetail(card, dday));
  return node;
}

// 내 정보가 없을 때의 첫 화면으로 되돌린다.
function resetHome() {
  recommendCount += 1;     // 기다리던 결과는 버린다.
  $("hello").textContent = "안녕하세요";
  $("hello-next").innerHTML = HELLO_NEXT;
  $("for-you").hidden = true;
}

function showForYou(data) {
  // 서버의 인사말 "3학년이시네요. 8일 뒤 마감되는 장학금이 있어요."를 두 줄로 나눈다.
  const [hello, ...next] = data.greeting.split(". ");
  $("hello").textContent = hello;
  $("hello-next").textContent = next.join(". ").replace(/\.$/, "");

  const box = $("for-you");
  box.replaceChildren();
  box.hidden = data.benefits.length === 0;
  if (box.hidden) return;
  data.benefits.forEach((item) =>
    box.append(forYouCard(item, data.dday_badges.find((b) => b.benefit_id === item.card.id))));
  box.scrollLeft = 0;
}

slideByWheel($("for-you"));

async function loadForYou(profile) {
  recommendCount += 1;
  const mine = recommendCount;
  const box = $("for-you");
  $("hello").textContent = `${profile.grade}학년이시네요`;
  $("hello-next").textContent = "맞는 혜택을 찾고 있어요";
  box.hidden = false;
  box.replaceChildren(element(`<div class="loading"><i></i><i></i><i></i></div>`));
  try {
    const data = await requestRecommend(profile);
    if (mine === recommendCount) showForYou(data);
  } catch (error) {
    if (mine !== recommendCount) return;
    console.error(error);
    $("hello-next").textContent = "맞춤 혜택을 불러오지 못했어요";
    box.replaceChildren(actionButton("다시 시도", () => loadForYou(profile)));
  }
}

// 저장한 값이 선택된 상태로 내 정보 화면을 연다.
$("menu").addEventListener("click", () => {
  const profile = readProfile();
  const form = $("profile-form");
  form.reset();
  $("clear-profile").hidden = !profile;
  if (profile) {
    form.elements.department.value = profile.department;
    for (const input of form.querySelectorAll("input")) {
      input.checked = input.name === "grade"
        ? Number(input.value) === profile.grade : profile.interests.includes(input.value);
    }
  }
  profileFrom = history.state?.screen || "home";
  go("profile");
});

// 내 정보를 저장하거나 지운 뒤 첫 화면으로 간다.
function goHome() {
  if (profileFrom === "home") return history.back();
  conversation += 1;       // 채팅에서 열었으면 기다리던 답변은 버린다.
  setWaiting(false);
  history.replaceState({ screen: "home" }, "");
  show("home");
  screens.home.scrollTop = 0;
}

$("profile-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const profile = {
    grade: Number(form.get("grade")),
    department: form.get("department"),
    interests: form.getAll("interest"),
  };
  localStorage.setItem("profile", JSON.stringify(profile));
  loadForYou(profile);
  goHome();
});

$("clear-profile").addEventListener("click", () => {
  localStorage.removeItem("profile");
  resetHome();
  goHome();
});

// ─────────────────────────────────────────────
// 7. 버튼 연결
// ─────────────────────────────────────────────
document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => ask(button.dataset.prompt));
});

$("composer").addEventListener("submit", (event) => {
  event.preventDefault();
  if (waiting) return;
  ask($("message").value);
  $("message").value = "";
});

$("back").addEventListener("click", () => history.back());

window.addEventListener("popstate", (event) => {
  const name = event.state?.screen || "home";
  if (name === "home") { conversation += 1; setWaiting(false); }  // 기다리던 답변은 버린다.
  show(name);
});

history.replaceState({ screen: "home" }, "");
// 저장된 정보가 있으면 접속하자마자 맞춤 혜택을 먼저 알려준다.
if (readProfile()) {
  loadForYou(readProfile());
} else {  // 아직 고르지 않았으면 메뉴 아래에 안내를 잠깐 보여준다.
  $("menu-tip").hidden = false;
  setTimeout(() => { $("menu-tip").hidden = true; }, TIP_TIME);
}
