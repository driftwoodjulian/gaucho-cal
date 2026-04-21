import React, { useState, useEffect, useRef } from 'react';
import { Mic, Activity, Zap, MessageSquare, X, Bot } from 'lucide-react';

const HarvesterVoice = ({ userId, onActionComplete, volume, sensitivity, isAudioLinked, activateNeuralLink }) => {
  const [harvesterState, setHarvesterState] = useState('IDLE');
  const [interimText, setInterimText] = useState('');
  const [history, setHistory] = useState([]);
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [hasNewMessage, setHasNewMessage] = useState(false);

  const stateRef = useRef('IDLE');
  const spokenTextRef = useRef('');
  const historyRef = useRef([]);
  const recognitionRef = useRef(null);
  const synthesisRef = useRef(window.speechSynthesis);
  const scrollRef = useRef(null);
  
  const WAKE_WORD = "harvester hear my will";
  const SLEEP_WORD = "harvester do my will";

  // Sync refs for closure safety
  useEffect(() => { stateRef.current = harvesterState; }, [harvesterState]);
  useEffect(() => { historyRef.current = history; }, [history]);
  
  // Auto-scroll history
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [history, isHistoryOpen]);

  const normalize = (str) => str.toLowerCase().replace(/[^a-z0-9 ]/g, "").trim();

  const speak = (text) => {
    if (!synthesisRef.current) return;
    synthesisRef.current.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const voices = synthesisRef.current.getVoices();
    const femaleVoice = voices.find(v => v.name.includes("Female") || v.name.includes("Samantha") || v.name.includes("Google US English"));
    if (femaleVoice) utterance.voice = femaleVoice;
    utterance.pitch = 1.1;
    utterance.rate = 0.9;
    synthesisRef.current.speak(utterance);
  };

  const addMessage = (role, text) => {
    const newMessage = { role, text, timestamp: new Date().toLocaleTimeString() };
    setHistory(prev => [...prev, newMessage]);
    if (!isHistoryOpen && role === 'harvester') setHasNewMessage(true);
  };

  // Listen for audio link activation to start recognition
  useEffect(() => {
    if (isAudioLinked && recognitionRef.current) {
       try { recognitionRef.current.start(); } catch(e){}
       speak("Neural link synchronized, master.");
       addMessage('harvester', "Neural link synchronized. Microphones are now at peak receptivity.");
    }
  }, [isAudioLinked]);

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;
    
    recognitionRef.current = new SpeechRecognition();
    recognitionRef.current.continuous = true;
    recognitionRef.current.interimResults = true;
    recognitionRef.current.lang = 'en-US';

    recognitionRef.current.onresult = (event) => {
      let currentInterim = '';
      let finalSegment = '';
      for (let i = event.resultIndex; i < event.results.length; ++i) {
        if (event.results[i].isFinal) finalSegment += event.results[i][0].transcript;
        else currentInterim += event.results[i][0].transcript;
      }

      const normalizedText = normalize(finalSegment || currentInterim);
      if (normalizedText) setInterimText(normalizedText);

      const currentState = stateRef.current;
      const normalizedWake = normalize(WAKE_WORD);
      const normalizedSleep = normalize(SLEEP_WORD);

      // Low volume warning threshold (visual-only)
      if (normalizedText && volume < 5) {
          // You're too quiet
      }

      if (currentState === 'IDLE' && normalizedText.includes(normalizedWake)) {
        speak("What is your will, master?");
        addMessage('harvester', "What is your will, master?");
        spokenTextRef.current = '';
        setHarvesterState('ACQUISITION');
        setInterimText('');
      } 
      else if (currentState === 'ACQUISITION' || currentState === 'CLARIFICATION') {
        if (normalizedText.includes(normalizedSleep)) {
          const cleanedSegment = normalizedText.replace(normalizedSleep, '').trim();
          const fullQuery = (spokenTextRef.current + " " + cleanedSegment).trim();
          addMessage('user', fullQuery || "Executed willpower.");
          setHarvesterState('EXECUTING');
          setInterimText('');
          handleExecution(fullQuery);
        } else if (finalSegment) {
          spokenTextRef.current += " " + normalize(finalSegment);
        }
      }
    };

    recognitionRef.current.onend = () => {
      if (recognitionRef.current && isAudioLinked) try { recognitionRef.current.start(); } catch(e){}
    };

    // No auto-start to avoid permission errors on load
    return () => { if (recognitionRef.current) recognitionRef.current.stop(); };
  }, [isAudioLinked]);

  const handleExecution = async (finalQuery) => {
    try {
      const res = await fetch('/api/harvester-intent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: parseInt(userId),
          transcribed_text: finalQuery,
          model_name: "llama3.2:3b"
        })
      });
      const data = await res.json();
      
      const responseText = data.verbal_response || data.question || "I have analyzed your request, master.";
      speak(responseText);
      addMessage('harvester', responseText);

      if (data.action === 'clarify') {
        setHarvesterState('CLARIFICATION');
      } else {
        if (onActionComplete) onActionComplete();
        setHarvesterState('IDLE');
      }
    } catch (err) {
      speak("System error encountered.");
      addMessage('harvester', "Neural transmission failed.");
      setHarvesterState('IDLE');
    }
  };

  const isAtTop = harvesterState !== 'IDLE';

  return (
    <>

      {/* History Toggle Button */}
      <button 
        onClick={() => { setIsHistoryOpen(!isHistoryOpen); setHasNewMessage(false); }}
        className={`fixed bottom-8 left-8 p-4 rounded-full glass-panel border border-gray-700/50 text-gray-300 hover:text-accent transition-all z-[101] shadow-2xl ${hasNewMessage ? 'animate-bounce border-accent bg-accent/10' : ''}`}
      >
        {isHistoryOpen ? <X size={24} /> : <MessageSquare size={24} />}
      </button>

      {/* History Sidebar */}
      {isHistoryOpen && (
        <div className="fixed inset-y-0 left-0 w-80 bg-[#0a0a0f]/95 backdrop-blur-2xl border-r border-gray-800 z-[102] transition-all animate-slide-in flex flex-col shadow-[20px_0_40px_rgba(0,0,0,0.5)]">
          <div className="p-6 border-b border-gray-800 flex justify-between items-center">
            <h2 className="text-sm font-black text-gray-400 uppercase tracking-widest flex items-center gap-2">
              <Zap size={16} className="text-accent" /> Neural Dialogue
            </h2>
            <button onClick={() => setIsHistoryOpen(false)} className="text-gray-500 hover:text-white"><X size={20} /></button>
          </div>
          
          <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-hide">
            {history.map((msg, idx) => (
              <div key={idx} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                <div className={`max-w-[90%] p-3 rounded-2xl text-xs font-medium leading-relaxed ${msg.role === 'user' ? 'bg-accent/20 border border-accent/20 text-accent-light rounded-tr-none' : 'bg-gray-800/50 border border-gray-700/30 text-gray-200 rounded-tl-none'}`}>
                  {msg.text}
                </div>
                <span className="text-[8px] text-gray-600 mt-1 uppercase font-bold px-1">{msg.timestamp}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Dynamic Mic HUD */}
      <div className={`fixed transition-all duration-700 ease-in-out z-[101] flex flex-col items-center gap-2 ${isAtTop ? 'top-20 right-8 scale-110' : 'bottom-8 right-8 scale-100'}`}>
        <div className="relative group">
            {/* Volume Pulse Rings */}
            {isAudioLinked && (
               <>
                 <div 
                   className="absolute inset-0 rounded-full bg-accent/20 -z-10 animate-ping" 
                   style={{ 
                     opacity: Math.min(1, (volume * sensitivity) / 100),
                     transform: `scale(${1 + (volume * sensitivity) / 100})`
                   }} 
                 />
                 <div 
                   className="absolute inset-0 rounded-full border-2 border-accent/30 -z-10 transition-all duration-75" 
                   style={{ 
                     transform: `scale(${1 + (volume * sensitivity) / 200})`,
                     filter: `blur(${(volume * sensitivity) / 10}px)`
                   }} 
                 />
               </>
            )}

            <div 
               onClick={!isAudioLinked ? activateNeuralLink : undefined}
               className={`p-6 rounded-full border-2 shadow-2xl backdrop-blur-xl transition-all duration-500 flex items-center justify-center cursor-pointer
                ${harvesterState === 'IDLE' ? (isAudioLinked ? 'border-gray-800 text-gray-400 bg-gray-900/50' : 'border-accent/40 text-accent hover:scale-110 shadow-accent/20') : 
                  harvesterState === 'ACQUISITION' ? 'border-cyan-500 text-cyan-400 bg-cyan-950/40 shadow-cyan-500/20' : 
                  harvesterState === 'CLARIFICATION' ? 'border-purple-500 text-purple-400 bg-purple-950/40 shadow-purple-500/20' : 
                  'border-green-500 text-green-400 bg-green-950/40 shadow-green-500/20'}
                 ${!isAudioLinked ? 'animate-bounce' : ''}
              `}
            >
              {!isAudioLinked ? <Zap size={28} /> : (harvesterState === 'EXECUTING' ? <Activity className="animate-spin" size={28} /> : <Mic size={28} />)}
              
              {isAtTop && (
                 <div className="absolute -left-48 flex flex-col items-end gap-1 pointer-events-none">
                    <div className="bg-black/90 border border-gray-800 px-4 py-2 rounded-lg text-[10px] font-black text-white whitespace-nowrap shadow-xl">
                       {harvesterState} NEURAL MODE
                    </div>
                    {interimText && <div className="bg-accent/10 border border-accent/20 px-3 py-1 rounded-full text-[9px] font-bold text-accent animate-pulse italic">"{interimText}..."</div>}
                 </div>
              )}
            </div>
        </div>
      </div>
    </>
  );
};

export default HarvesterVoice;
