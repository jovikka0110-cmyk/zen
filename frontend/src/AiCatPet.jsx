import React, { useState, useEffect, useRef } from 'react';
import './AiCatPet.css';

export default function AiCatPet({ isRunningCode, codeOutput, isWorkspaceOpen, isCoding }) {
  // Moods: 'idle' | 'walking' | 'sleeping' | 'sad' | 'celebrating' | 'happy' | 'coding'
  const [mood, setMood] = useState('idle');
  const [message, setMessage] = useState("Hi! I'm Neko, your Zen AI Coding Pet! 🐾");
  const [hearts, setHearts] = useState([]);
  const [isMinimized, setIsMinimized] = useState(false);
  const [treatsCount, setTreatsCount] = useState(0);
  const [showBubble, setShowBubble] = useState(true);

  // Walking state along bottom
  const [walkOffset, setWalkOffset] = useState(0); // 0px to 260px
  const [walkDirection, setWalkDirection] = useState(1); // 1 = leftwards, -1 = rightwards

  // Custom Draggable position ({ left: number, top: number } | null)
  const [position, setPosition] = useState(null);
  const widgetRef = useRef(null);
  const isDraggingRef = useRef(false);
  const dragStartRef = useRef({ x: 0, y: 0 });
  const initialPosRef = useRef({ left: 0, top: 0 });
  const hasDraggedRef = useRef(false);

  const isWalkingRef = useRef(false);
  const bubbleTimeoutRef = useRef(null);
  const lastActivityRef = useRef(Date.now());

  // Mouse & Touch Drag Handlers to allow moving Neko anywhere on screen
  const handleStartDrag = (e) => {
    if (e.button !== undefined && e.button !== 0) return;

    const clientX = e.clientX ?? (e.touches && e.touches[0]?.clientX);
    const clientY = e.clientY ?? (e.touches && e.touches[0]?.clientY);
    if (clientX === undefined || clientY === undefined) return;

    isDraggingRef.current = true;
    hasDraggedRef.current = false;
    dragStartRef.current = { x: clientX, y: clientY };

    if (widgetRef.current) {
      const rect = widgetRef.current.getBoundingClientRect();
      initialPosRef.current = { left: rect.left, top: rect.top };
    }
  };

  useEffect(() => {
    const handleMoveDrag = (e) => {
      if (!isDraggingRef.current) return;

      const clientX = e.clientX ?? (e.touches && e.touches[0]?.clientX);
      const clientY = e.clientY ?? (e.touches && e.touches[0]?.clientY);
      if (clientX === undefined || clientY === undefined) return;

      const dx = clientX - dragStartRef.current.x;
      const dy = clientY - dragStartRef.current.y;

      if (Math.abs(dx) > 4 || Math.abs(dy) > 4) {
        hasDraggedRef.current = true;
      }

      let newLeft = initialPosRef.current.left + dx;
      let newTop = initialPosRef.current.top + dy;

      const maxLeft = Math.max(0, window.innerWidth - 150);
      const maxTop = Math.max(0, window.innerHeight - 150);
      newLeft = Math.max(5, Math.min(newLeft, maxLeft));
      newTop = Math.max(5, Math.min(newTop, maxTop));

      setPosition({ left: newLeft, top: newTop });
    };

    const handleEndDrag = () => {
      isDraggingRef.current = false;
    };

    window.addEventListener('mousemove', handleMoveDrag);
    window.addEventListener('mouseup', handleEndDrag);
    window.addEventListener('touchmove', handleMoveDrag);
    window.addEventListener('touchend', handleEndDrag);

    return () => {
      window.removeEventListener('mousemove', handleMoveDrag);
      window.removeEventListener('mouseup', handleEndDrag);
      window.removeEventListener('touchmove', handleMoveDrag);
      window.removeEventListener('touchend', handleEndDrag);
    };
  }, []);

  // Web Audio Synthesizers (100% self-contained, no external asset dependencies)
  const playCuteMeow = () => {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      const now = ctx.currentTime;
      osc.frequency.setValueAtTime(540, now);
      osc.frequency.exponentialRampToValueAtTime(920, now + 0.12);
      osc.frequency.exponentialRampToValueAtTime(760, now + 0.24);
      gain.gain.setValueAtTime(0.12, now);
      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.24);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.25);
    } catch (e) { }
  };

  const playSadMeow = () => {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      const now = ctx.currentTime;
      // mournful downward slide
      osc.frequency.setValueAtTime(640, now);
      osc.frequency.exponentialRampToValueAtTime(360, now + 0.38);
      gain.gain.setValueAtTime(0.1, now);
      gain.gain.exponentialRampToValueAtTime(0.005, now + 0.38);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.39);
    } catch (e) { }
  };

  const playPurr = () => {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'triangle';
      const now = ctx.currentTime;
      osc.frequency.setValueAtTime(80, now);
      osc.frequency.linearRampToValueAtTime(115, now + 0.16);
      osc.frequency.linearRampToValueAtTime(85, now + 0.32);
      gain.gain.setValueAtTime(0.08, now);
      gain.gain.exponentialRampToValueAtTime(0.005, now + 0.32);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.33);
    } catch (e) { }
  };

  const spawnHeart = () => {
    const id = Date.now() + Math.random();
    const x = Math.floor(Math.random() * 40) - 20;
    setHearts(prev => [...prev.slice(-6), { id, x }]);
    setTimeout(() => {
      setHearts(prev => prev.filter(h => h.id !== id));
    }, 1200);
  };

  const showSpeechBubble = (text, duration = 4500) => {
    setMessage(text);
    setShowBubble(true);
    if (bubbleTimeoutRef.current) clearTimeout(bubbleTimeoutRef.current);
    bubbleTimeoutRef.current = setTimeout(() => {
      setShowBubble(false);
    }, duration);
  };

  // 1. BEHAVIOR: Sleep when user is coding; Walk when user is not coding
  useEffect(() => {
    if (isCoding) {
      setMood('sleeping');
      showSpeechBubble("Shh... hooman is coding... Nap time for Neko! Zzz 💤", 3000);
    } else {
      // Wake up and walk when user stops coding
      setMood(prev => (prev === 'sleeping' || prev === 'idle' ? 'walking' : prev));
      if (mood === 'sleeping') {
        playCuteMeow();
        showSpeechBubble("Yawn~ Good coding break! Time to stretch paws and walk! 🐾", 3500);
      }
    }
  }, [isCoding]);

  // 2. BEHAVIOR: Sad on wrong answer / error; celebrate on success
  useEffect(() => {
    if (!codeOutput) return;

    if (codeOutput.success) {
      setMood('celebrating');
      playCuteMeow();
      spawnHeart();
      spawnHeart();
      showSpeechBubble("🎉 Purr-fect! Exit code 0! You're a coding wizard! 🐾✨", 5000);
      const timer = setTimeout(() => {
        setMood(isCoding ? 'sleeping' : 'walking');
      }, 5000);
      return () => clearTimeout(timer);
    } else {
      // Gets sad for wrong answer / code error
      setMood('sad');
      playSadMeow();
      showSpeechBubble("nee yerangi aadu kabilaa!!😿 🐾", 6000);
      const timer = setTimeout(() => {
        setMood(prev => (prev === 'sad' ? (isCoding ? 'sleeping' : 'walking') : prev));
      }, 7000);
      return () => clearTimeout(timer);
    }
  }, [codeOutput]);

  // Reaction to active code running
  useEffect(() => {
    if (isRunningCode) {
      setMood('coding');
      showSpeechBubble("yenaku apove theriuma neega periya aalu nu! 🐾⚡", 4000);
    }
  }, [isRunningCode]);

  // 3. BEHAVIOR: Keep cat walking whenever user is not coding and cat is idle or waking up
  useEffect(() => {
    if (!isCoding && !isRunningCode && !isMinimized && (mood === 'idle' || mood === 'sleeping')) {
      const timer = setTimeout(() => {
        setMood('walking');
      }, 1000);
      return () => clearTimeout(timer);
    }
  }, [isCoding, isRunningCode, isMinimized, mood]);

  // Walk position stepper when in walking mood (Very slow & calm stroll)
  useEffect(() => {
    if (mood !== 'walking' || isMinimized || position !== null) return;

    const stepInterval = setInterval(() => {
      setWalkOffset(prev => {
        let next = prev + walkDirection * 0.35;
        if (next >= 160) {
          setWalkDirection(-1);
          return 160;
        } else if (next <= 0) {
          setWalkDirection(1);
          return 0;
        }
        return next;
      });
    }, 60);

    return () => clearInterval(stepInterval);
  }, [mood, walkDirection, isMinimized, position]);

  // Petting interaction
  const handlePetCat = () => {
    if (mood === 'sad') {
      setMood('happy');
      playCuteMeow();
      spawnHeart();
      showSpeechBubble("Sniff... thank you for the hug! I feel much better now! 💖🐾", 4000);
      return;
    }

    if (mood === 'sleeping') {
      setMood('happy');
      playCuteMeow();
      showSpeechBubble("*Stretches paws* Yawn LOVE YOU BABE!!! 🐾", 3500);
      return;
    }

    setMood('happy');
    playPurr();
    spawnHeart();

    const petRemarks = [
      "Purrrrrr~ You pet me! +15 Coding Focus! 💖",
      "Meow! Keep typing, your code logic is looking sleek! 🐾",
      "*Nuzzles screen lovingly* I believe in your code, hooman! ✨",
      "Purr~ Zero bugs in my fur, zero bugs in your functions! 🐱",
      "Soft paws, fast keys! Let's conquer this challenge! 🚀",
      "neegaa rombaa nallavangaa!!!🐱💖"
    ];
    showSpeechBubble(petRemarks[Math.floor(Math.random() * petRemarks.length)], 4000);
  };

  // Snack action
  const handleFeedSnack = (e) => {
    e.stopPropagation();
    setTreatsCount(prev => prev + 1);
    setMood('celebrating');
    playCuteMeow();
    spawnHeart();
    showSpeechBubble(`Nom nom nom! 🐟 AI Fish Treat #${treatsCount + 1}! Paws powered up! ✨`, 3500);
    setTimeout(() => setMood('happy'), 3500);
  };

  // Joke action
  const handleTellJoke = (e) => {
    e.stopPropagation();
    setMood('happy');
    playCuteMeow();
    const jokes = [
      "Why do programmers love cats? Because cats also stare at bugs for hours! 🐛🐾",
      "There are 10 types of cats: those who understand binary, and those who nap on keyboards! 💤",
      "Pro-Tip: If code gets too stressful, take a 5-minute cat nap! 🐱",
      "My paws reviewed your code... Approved for deployment! 🐾✅"
    ];
    showSpeechBubble(jokes[Math.floor(Math.random() * jokes.length)], 5000);
  };

  // Toggle sleep manually
  const handleToggleSleep = (e) => {
    e.stopPropagation();
    if (mood === 'sleeping') {
      setMood('idle');
      playCuteMeow();
      showSpeechBubble("I'm awake and ready to watch you code! 🐾", 3000);
    } else {
      setMood('sleeping');
      showSpeechBubble("Zzz... Taking a cat nap... Tap me to wake! 💤", 3000);
    }
  };

  if (isMinimized) {
    return (
      <div
        className="cat-pet-minimized"
        onClick={() => { setIsMinimized(false); playCuteMeow(); showSpeechBubble("I'm back, hooman! 🐾", 3000); }}
        title="Open AI Cat Companion"
      >
        <span className="cat-mini-avatar">🐱</span>
        <span className="cat-mini-dot"></span>
      </div>
    );
  }

  // Calculate position (custom dragged position or bottom edge stroll)
  const widgetStyle = position
    ? {
      position: 'fixed',
      left: `${position.left}px`,
      top: `${position.top}px`,
      bottom: 'auto',
      right: 'auto',
      transform: walkDirection === -1 && mood === 'walking' && position === null ? 'scaleX(-1)' : 'scaleX(1)'
    }
    : {
      right: `calc(28px + ${walkOffset}px)`,
      transform: walkDirection === -1 && mood === 'walking' ? 'scaleX(-1)' : 'scaleX(1)'
    };

  return (
    <div
      id="ai-cat-pet-widget"
      ref={widgetRef}
      className={`ai-cat-pet-widget ${mood}`}
      style={widgetStyle}
    >
      {/* Floating Hearts */}
      {hearts.map(h => (
        <span key={h.id} className="floating-heart" style={{ left: `calc(50% + ${h.x}px)` }}>
          ❤️
        </span>
      ))}

      {/* Speech Bubble (Counter-rotated if cat is flipped) */}
      {showBubble && (
        <div
          className="cat-speech-bubble"
          onClick={(e) => e.stopPropagation()}
          style={walkDirection === -1 && mood === 'walking' && position === null ? { transform: 'scaleX(-1)' } : {}}
        >
          <div className="cat-bubble-content">{message}</div>
          <button
            type="button"
            className="cat-bubble-close"
            onClick={() => setShowBubble(false)}
            title="Dismiss bubble"
          >
            ×
          </button>
          <div className="cat-bubble-arrow"></div>
        </div>
      )}

      {/* Interactive SVG Cat Graphic (Draggable) */}
      <div
        className={`cat-avatar-container ${mood === 'walking' ? 'walking-anim' : ''}`}
        onMouseDown={handleStartDrag}
        onTouchStart={handleStartDrag}
        onClick={(e) => {
          if (hasDraggedRef.current) {
            hasDraggedRef.current = false;
            return;
          }
          handlePetCat();
        }}
        title="Drag Neko anywhere on screen! Click to pet!"
      >
        <div className={`cat-aura-glow ${mood}`}></div>

        <svg
          viewBox="0 0 140 140"
          className="cat-svg-graphic"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <linearGradient id="cyberFur" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#1E293B" />
              <stop offset="50%" stopColor="#0F172A" />
              <stop offset="100%" stopColor="#090D16" />
            </linearGradient>
            <linearGradient id="earPink" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FF77B4" />
              <stop offset="100%" stopColor="#8E2DE2" />
            </linearGradient>
            <linearGradient id="neonGaze" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#00F5A0" />
              <stop offset="100%" stopColor="#00F2FE" />
            </linearGradient>
            <linearGradient id="sadGaze" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#38BDF8" />
              <stop offset="100%" stopColor="#6366F1" />
            </linearGradient>
            <linearGradient id="bellGold" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FFE066" />
              <stop offset="100%" stopColor="#FF9F1C" />
            </linearGradient>
          </defs>

          {/* Wagging Animated Tail */}
          <path
            className="cat-tail"
            d="M 105 105 C 130 95, 135 70, 118 60 C 112 55, 108 65, 112 75 C 118 85, 105 95, 95 105 Z"
            fill="url(#cyberFur)"
            stroke={mood === 'sad' ? "#64748B" : "#00F2FE"}
            strokeWidth="1.2"
          />

          {/* Cat Body */}
          <ellipse
            cx="70"
            cy="98"
            rx="36"
            ry="28"
            fill="url(#cyberFur)"
            stroke={mood === 'sad' ? "#64748B" : "#00F2FE"}
            strokeWidth="1.5"
          />

          {/* Chest Patch */}
          <ellipse cx="70" cy="95" rx="16" ry="14" fill="rgba(0, 242, 254, 0.12)" />

          {/* Ears: Droop down when sad */}
          {mood === 'sad' ? (
            <g className="cat-drooping-ears">
              {/* Left Drooping Ear */}
              <polygon points="40,58 20,40 52,42" fill="url(#cyberFur)" stroke="#64748B" strokeWidth="1.5" />
              <polygon points="38,54 26,42 48,44" fill="url(#earPink)" opacity="0.6" />
              {/* Right Drooping Ear */}
              <polygon points="100,58 120,40 88,42" fill="url(#cyberFur)" stroke="#64748B" strokeWidth="1.5" />
              <polygon points="102,54 114,42 92,44" fill="url(#earPink)" opacity="0.6" />
            </g>
          ) : (
            <g className="cat-regular-ears">
              {/* Left Ear */}
              <polygon points="40,55 30,18 60,35" fill="url(#cyberFur)" stroke="#00F2FE" strokeWidth="1.5" className="cat-ear ear-left" />
              <polygon points="41,50 34,25 55,37" fill="url(#earPink)" opacity="0.85" className="cat-ear-inner" />

              {/* Right Ear */}
              <polygon points="100,55 110,18 80,35" fill="url(#cyberFur)" stroke="#00F2FE" strokeWidth="1.5" className="cat-ear ear-right" />
              <polygon points="99,50 106,25 85,37" fill="url(#earPink)" opacity="0.85" className="cat-ear-inner" />
            </g>
          )}

          {/* Cat Head */}
          <circle
            cx="70"
            cy="62"
            r="30"
            fill="url(#cyberFur)"
            stroke={mood === 'sad' ? "#64748B" : "#00F2FE"}
            strokeWidth="1.5"
          />

          {/* Whiskers Left */}
          <line x1="28" y1="64" x2="48" y2="66" stroke="#00F2FE" strokeWidth="1" opacity={mood === 'sad' ? '0.4' : '0.75'} />
          <line x1="26" y1="70" x2="48" y2="70" stroke="#00F2FE" strokeWidth="1" opacity={mood === 'sad' ? '0.4' : '0.75'} />
          <line x1="30" y1="76" x2="48" y2="73" stroke="#00F2FE" strokeWidth="1" opacity={mood === 'sad' ? '0.4' : '0.75'} />

          {/* Whiskers Right */}
          <line x1="112" y1="64" x2="92" y2="66" stroke="#00F2FE" strokeWidth="1" opacity={mood === 'sad' ? '0.4' : '0.75'} />
          <line x1="114" y1="70" x2="92" y2="70" stroke="#00F2FE" strokeWidth="1" opacity={mood === 'sad' ? '0.4' : '0.75'} />
          <line x1="110" y1="76" x2="92" y2="73" stroke="#00F2FE" strokeWidth="1" opacity={mood === 'sad' ? '0.4' : '0.75'} />

          {/* Eyes State Engine */}
          {mood === 'sleeping' ? (
            /* Sleeping Happy Arcs ^ ^ */
            <g className="cat-sleeping-eyes">
              <path d="M 48 60 Q 56 52 64 60" fill="none" stroke="#00F5A0" strokeWidth="2.5" strokeLinecap="round" />
              <path d="M 76 60 Q 84 52 92 60" fill="none" stroke="#00F5A0" strokeWidth="2.5" strokeLinecap="round" />
            </g>
          ) : mood === 'sad' ? (
            /* Sad Tearful Eyes with Glistening Tear */
            <g className="cat-sad-eyes">
              <ellipse cx="56" cy="58" rx="8" ry="9" fill="url(#sadGaze)" />
              <ellipse cx="84" cy="58" rx="8" ry="9" fill="url(#sadGaze)" />
              {/* Highlights */}
              <circle cx="54" cy="56" r="3.5" fill="#FFFFFF" opacity="0.9" />
              <circle cx="82" cy="56" r="3.5" fill="#FFFFFF" opacity="0.9" />
              {/* Sad Teardrop */}
              <path d="M 88 66 C 88 66, 92 73, 90 75 C 88 77, 85 75, 88 66 Z" fill="#38BDF8" className="cat-teardrop" />
            </g>
          ) : mood === 'celebrating' ? (
            /* Starry Celebration Eyes ★ ★ */
            <g className="cat-starry-eyes">
              <text x="50" y="65" fontSize="16" fill="#FFD700" textAnchor="middle">★</text>
              <text x="90" y="65" fontSize="16" fill="#FFD700" textAnchor="middle">★</text>
            </g>
          ) : (
            /* Kawaii Cyber Eyes */
            <g className="cat-eyes-group">
              <ellipse cx="56" cy="58" rx="8" ry="9" fill="url(#neonGaze)" />
              <ellipse cx="84" cy="58" rx="8" ry="9" fill="url(#neonGaze)" />
              <circle cx="54" cy="55" r="3" fill="#FFFFFF" />
              <circle cx="58" cy="61" r="1.5" fill="#FFFFFF" />
              <circle cx="82" cy="55" r="3" fill="#FFFFFF" />
              <circle cx="86" cy="61" r="1.5" fill="#FFFFFF" />
            </g>
          )}

          {/* Nose */}
          <polygon points="70,68 67,65 73,65" fill={mood === 'sad' ? "#94A3B8" : "#FF77B4"} />

          {/* Mouth: Frown when sad, cute :3 otherwise */}
          {mood === 'sad' ? (
            <path d="M 66 74 Q 70 70 74 74" fill="none" stroke="#94A3B8" strokeWidth="1.5" strokeLinecap="round" />
          ) : (
            <path d="M 64 71 Q 67 75 70 71 Q 73 75 76 71" fill="none" stroke="#E2E8F0" strokeWidth="1.5" strokeLinecap="round" />
          )}

          {/* Paws: Animate stepping when walking */}
          <g className={`cat-paws-group ${mood === 'walking' ? 'stepping-paws' : ''}`}>
            <ellipse cx="56" cy="118" rx="8" ry="5" fill="#0F172A" stroke="#00F2FE" strokeWidth="1.2" className="paw-left" />
            <ellipse cx="84" cy="118" rx="8" ry="5" fill="#0F172A" stroke="#00F2FE" strokeWidth="1.2" className="paw-right" />
          </g>

          {/* Collar with Bell */}
          <path d="M 52 83 Q 70 90 88 83" fill="none" stroke="#FFD700" strokeWidth="2.5" strokeLinecap="round" />
          <circle cx="70" cy="88" r="4.5" fill="url(#bellGold)" stroke="#FFF" strokeWidth="0.8" />
        </svg>

        {/* Sleeping Zzz */}
        {mood === 'sleeping' && (
          <div className="cat-sleeping-zzz">
            <span>z</span><span>z</span><span>Z</span>
          </div>
        )}
      </div>

      {/* Mini Action Toolbar */}
      <div
        className="cat-action-toolbar"
        style={walkDirection === -1 && mood === 'walking' ? { transform: 'scaleX(-1)' } : {}}
      >
        <button
          type="button"
          className="cat-tool-btn"
          onClick={handleFeedSnack}
          title="Feed AI Fish Treat"
        >
          🐟
        </button>
        <button
          type="button"
          className="cat-tool-btn"
          onClick={handleTellJoke}
          title="Coding Joke & Motivation"
        >
          💡
        </button>
        <button
          type="button"
          className={`cat-tool-btn ${mood === 'sleeping' ? 'active' : ''}`}
          onClick={handleToggleSleep}
          title={mood === 'sleeping' ? "Wake up Neko" : "Let Neko sleep"}
        >
          {mood === 'sleeping' ? '☀️' : '💤'}
        </button>
        <button
          type="button"
          className="cat-tool-btn"
          onClick={(e) => { e.stopPropagation(); setIsMinimized(true); }}
          title="Minimize Pet"
        >
          —
        </button>
      </div>
    </div>
  );
}
