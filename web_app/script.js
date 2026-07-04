/**
 * Typing Speed Test — Web Application
 * =====================================
 * Developed by : Param Sangani
 * Version      : 2.0
 * Description  : WPM tracker with difficulty levels, countdown timer,
 *                free-flow typing, per-category leaderboards (localStorage).
 */

// ── Sample Texts ──────────────────────────────────────────────────────────────
const SAMPLE_TEXTS = {
    normal: [
        "The quick brown fox jumps over the lazy dog. This is a simple test of your typing speed. Try to type it as fast as you can without making any mistakes.",
        "Programming is the process of creating a set of instructions that tell a computer how to perform a task. It can be done using a variety of computer programming languages.",
        "A journey of a thousand miles begins with a single step. Success is not final, failure is not fatal: it is the courage to continue that counts in the end.",
        "The Internet is a vast network that connects computers all over the world. Through the Internet, people can share information and communicate from anywhere with an Internet connection.",
        "Design is not just what it looks like and feels like. Design is how it works. Innovation distinguishes between a leader and a follower."
    ],
    numbers: [
        "In 1989, the World Wide Web was invented by Tim Berners-Lee. There are now over 1.8 billion websites.",
        "A year has 365 days, 52 weeks, and 12 months. An hour has 60 minutes, which is 3600 seconds.",
        "The distance from Earth to the Moon is about 238,855 miles or 384,400 kilometers.",
        "I need 4 apples, 2 bananas, 12 oranges, and 300 grams of flour to make this recipe for 8 people."
    ],
    hard: [
        "Email me at john.doe@example.com! We'll meet at 9:45 AM (EST) on Friday, 12/04/2026.",
        "function add(a, b) { return a + b; } // This is a simple JavaScript function! Isn't it cool?",
        "\"Wait!\" she shouted. \"Did you really buy 4,500 shares of $AAPL? That's crazy!\"",
        "The recipe calls for: 1/2 cup sugar, 3/4 tsp salt, & 2 tbsp oil. Bake @ 350F for ~45 mins."
    ]
};

const SPEED_RATINGS = [
    [120, "Lightning Fast!"],
    [100, "Excellent!"],
    [80,  "Great!"],
    [60,  "Good"],
    [40,  "Average"],
    [0,   "Keep Practising"],
];

// ── DOM References ────────────────────────────────────────────────────────────
const textDisplay      = document.getElementById('text-display');
const typeInput        = document.getElementById('type-input');
const timeDisplay      = document.getElementById('time-display');
const wpmDisplay       = document.getElementById('wpm-display');
const accDisplay       = document.getElementById('acc-display');
const mistakesDisplay  = document.getElementById('mistakes-display');
const highscoreDisplay = document.getElementById('highscore-display');
const timeLimitSelect  = document.getElementById('time-limit-select');
const difficultySelect = document.getElementById('difficulty-select');
const restartBtn       = document.getElementById('restart-btn');
const resultMessage    = document.getElementById('result-message');
const finalRatingText  = document.getElementById('final-rating-text');
const finalWpmText     = document.getElementById('final-wpm-text');
const finalAcc         = document.getElementById('final-acc');
const finalMistakes    = document.getElementById('final-mistakes');
const newHighscorePrompt = document.getElementById('new-highscore-prompt');
const playerNameInput  = document.getElementById('player-name-input');
const saveScoreBtn     = document.getElementById('save-score-btn');
const leaderboardList  = document.getElementById('leaderboard-list');
const leaderboardEmpty = document.getElementById('leaderboard-empty');

// ── State ─────────────────────────────────────────────────────────────────────
let currentText    = "";
let startTime      = 0;
let isPlaying      = false;
let timerInterval  = null;
let leaderboard    = [];
let timeLimit      = 60;
let difficulty     = "normal";
let currentMistakes = 0;
let correctChars   = 0;
let finalScoreData = null;

// ── Init ──────────────────────────────────────────────────────────────────────
function init() {
    loadLeaderboard();

    // Load preferences
    try {
        const prefTime = localStorage.getItem('prefTime');
        const prefDiff = localStorage.getItem('prefDiff');
        if (prefTime) timeLimitSelect.value = prefTime;
        if (prefDiff) difficultySelect.value = prefDiff;
    } catch (_) {}

    restartBtn.addEventListener('click', startGame);
    typeInput.addEventListener('input', handleTyping);

    timeLimitSelect.addEventListener('change', e => {
        timeLimit = parseInt(e.target.value);
        try { localStorage.setItem('prefTime', timeLimit); } catch (_) {}
        updateLeaderboardDisplay();
        startGame();
    });

    difficultySelect.addEventListener('change', e => {
        difficulty = e.target.value;
        try { localStorage.setItem('prefDiff', difficulty); } catch (_) {}
        updateLeaderboardDisplay();
        startGame();
    });

    saveScoreBtn.addEventListener('click', saveNewHighScore);

    // Keyboard shortcut: Escape → restart
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') startGame();
    });

    timeLimit  = parseInt(timeLimitSelect.value);
    difficulty = difficultySelect.value;
    updateLeaderboardDisplay();
}

// ── Leaderboard ───────────────────────────────────────────────────────────────
function loadLeaderboard() {
    try {
        const saved = localStorage.getItem('typingLeaderboard');
        leaderboard = saved ? JSON.parse(saved) : [];
    } catch (_) {
        leaderboard = [];
    }
}

function getFilteredLeaderboard() {
    return leaderboard
        .filter(e => e.timeLimit === timeLimit && e.difficulty === difficulty)
        .sort((a, b) => b.wpm - a.wpm)
        .slice(0, 5);
}

function updateLeaderboardDisplay() {
    const filtered = getFilteredLeaderboard();

    highscoreDisplay.textContent = filtered.length > 0 ? filtered[0].wpm : "0";

    leaderboardList.innerHTML = '';
    if (filtered.length === 0) {
        leaderboardEmpty.classList.remove('hidden');
        return;
    }
    leaderboardEmpty.classList.add('hidden');

    filtered.forEach((entry, i) => {
        const li = document.createElement('li');
        li.className = i === 0 ? 'lb-gold' : '';
        li.innerHTML =
            `<span class="lb-rank">#${i + 1}</span>
             <span class="lb-name">${escapeHtml(entry.name)}</span>
             <span><span class="lb-wpm">${entry.wpm} WPM</span> <span class="lb-acc">(${entry.acc}%)</span></span>
             <span class="lb-date">${new Date(entry.date).toLocaleDateString()}</span>`;
        leaderboardList.appendChild(li);
    });
}

function escapeHtml(str) {
    return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

// ── Game ──────────────────────────────────────────────────────────────────────
function startGame() {
    clearInterval(timerInterval);
    isPlaying      = false;
    currentMistakes = 0;
    correctChars   = 0;
    finalScoreData = null;

    const textOptions = SAMPLE_TEXTS[difficulty];
    currentText = textOptions[Math.floor(Math.random() * textOptions.length)];

    // Render character spans
    textDisplay.innerHTML = '';
    [...currentText].forEach(char => {
        const span = document.createElement('span');
        span.textContent = char;
        span.className   = 'char';
        textDisplay.appendChild(span);
    });

    typeInput.value    = '';
    typeInput.disabled = false;
    typeInput.focus();

    timeDisplay.textContent    = `${timeLimit}.0s`;
    wpmDisplay.textContent     = '0';
    accDisplay.textContent     = '100%';
    mistakesDisplay.textContent = '0';
    resultMessage.classList.add('hidden');
    newHighscorePrompt.classList.add('hidden');
    updateCharacterStyles();
}

function handleTyping() {
    const typedText = typeInput.value;

    if (!isPlaying && typedText.length > 0) {
        isPlaying = true;
        startTime = Date.now();
        timerInterval = setInterval(tick, 100);
    }

    if (!isPlaying) return;

    updateCharacterStyles();

    if (typedText.length >= currentText.length) {
        endGame();
    }
}

function updateCharacterStyles() {
    const typedChars = [...typeInput.value];
    const allSpans   = textDisplay.querySelectorAll('span.char');
    let mistakes = 0, correct = 0;

    allSpans.forEach((span, i) => {
        span.className = 'char';
        if (i < typedChars.length) {
            if (typedChars[i] === span.textContent) {
                span.classList.add('correct');
                correct++;
            } else {
                span.classList.add('incorrect');
                mistakes++;
            }
        } else if (i === typedChars.length) {
            span.classList.add('current');
        }
    });

    currentMistakes = mistakes;
    correctChars    = correct;

    if (typedChars.length > 0) {
        const acc = Math.max(0, Math.round(((typedChars.length - mistakes) / typedChars.length) * 100));
        accDisplay.textContent      = `${acc}%`;
        mistakesDisplay.textContent = mistakes;
    }
}

function tick() {
    if (!isPlaying) return;

    const elapsed   = (Date.now() - startTime) / 1000;
    const remaining = Math.max(0, timeLimit - elapsed);
    timeDisplay.textContent = `${remaining.toFixed(1)}s`;

    if (elapsed > 0) {
        const wpm = Math.round((correctChars / 5) / (elapsed / 60));
        wpmDisplay.textContent = wpm;
    }

    if (elapsed >= timeLimit) {
        endGame(timeLimit);
    }
}

function getSpeedRating(wpm) {
    for (const [threshold, label] of SPEED_RATINGS) {
        if (wpm >= threshold) return label;
    }
    return SPEED_RATINGS[SPEED_RATINGS.length - 1][1];
}

function endGame(forcedTime = null) {
    if (!isPlaying) return; // Guard against double-call

    isPlaying = false;
    clearInterval(timerInterval);

    const elapsed   = forcedTime ?? ((Date.now() - startTime) / 1000);
    const finalWpm  = elapsed > 0 ? Math.max(0, Math.round((correctChars / 5) / (elapsed / 60))) : 0;
    const totalTyped = typeInput.value.length;
    const accuracy  = totalTyped > 0 ? Math.round(((totalTyped - currentMistakes) / totalTyped) * 100) : 0;

    timeDisplay.textContent = `${elapsed.toFixed(1)}s`;
    wpmDisplay.textContent  = finalWpm;
    accDisplay.textContent  = `${accuracy}%`;
    typeInput.disabled      = true;

    finalRatingText.textContent = getSpeedRating(finalWpm);
    finalWpmText.textContent    = `${finalWpm} WPM`;
    finalAcc.textContent        = `${accuracy}%`;
    finalMistakes.textContent   = currentMistakes;
    resultMessage.classList.remove('hidden');

    const filtered      = getFilteredLeaderboard();
    const isNewHighScore = finalWpm > 0 && (
        filtered.length < 5 || finalWpm > filtered[filtered.length - 1].wpm
    );

    if (isNewHighScore) {
        newHighscorePrompt.classList.remove('hidden');
        finalScoreData = { wpm: finalWpm, acc: accuracy, date: Date.now(), timeLimit, difficulty };
    }
}

function saveNewHighScore() {
    const name = (playerNameInput.value.trim() || 'Anonymous').slice(0, 20);
    if (!finalScoreData) return;

    leaderboard.push({ ...finalScoreData, name });
    try {
        localStorage.setItem('typingLeaderboard', JSON.stringify(leaderboard));
    } catch (_) { /* storage full */ }

    updateLeaderboardDisplay();
    newHighscorePrompt.classList.add('hidden');
    playerNameInput.value = '';
    finalScoreData = null;
}

// ── Boot ──────────────────────────────────────────────────────────────────────
init();
