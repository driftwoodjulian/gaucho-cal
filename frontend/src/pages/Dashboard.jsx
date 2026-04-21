import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Mic, Activity, TrendingDown, Target, AlertTriangle, Trash2, LineChart as LineChartIcon, Check, Calendar, User, X, Radio, Sliders, ShieldAlert } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, CartesianGrid, BarChart, Bar } from 'recharts';
import HarvesterVoice from '../components/HarvesterVoice';

const Dashboard = () => {
  const [isRecording, setIsRecording] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [aiResponse, setAiResponse] = useState(null);
  const [trajectoryData, setTrajectoryData] = useState(null);
  const [warning, setWarning] = useState(null);
  const [aiModel, setAiModel] = useState('llama3.2:3b');
  const [manualText, setManualText] = useState('');
  const [goalData, setGoalData] = useState(null);
  const [goalWeightInput, setGoalWeightInput] = useState('');
  const [goalDateInput, setGoalDateInput] = useState('');

  const [exactName, setExactName] = useState('');
  const [exactCal, setExactCal] = useState('');
  const [exactPro, setExactPro] = useState('');
  const [exactCarb, setExactCarb] = useState('');
  const [exactFat, setExactFat] = useState('');

  const [isProcessing, setIsProcessing] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [profileGender, setProfileGender] = useState('male');
  const [profileActivity, setProfileActivity] = useState(1.2);
  const [profileBfp, setProfileBfp] = useState('');

  // Audio Engine State
  const [volume, setVolume] = useState(0);
  const [sensitivity, setSensitivity] = useState(1.5);
  const [isAudioLinked, setIsAudioLinked] = useState(false);
  const [isSecure, setIsSecure] = useState(window.isSecureContext);
  const audioCtxRef = useRef(null);
  const analyserRef = useRef(null);
  const dataArrayRef = useRef(null);
  const animationRef = useRef(null);
  
  const userId = localStorage.getItem('user_id');

  const [todaysLogs, setTodaysLogs] = useState([]);
  const [weightHistory, setWeightHistory] = useState([]);
  const [recentMeals, setRecentMeals] = useState([]);
  const [newWeightInput, setNewWeightInput] = useState('');
  const [syncSuccess, setSyncSuccess] = useState(false);

  const fetchDashboardData = useCallback(() => {
    if (!userId) return;
    fetch(`/api/trajectory/${userId}`).then(res => res.json()).then(data => {
      if (!data.error) setTrajectoryData(data);
    });
    fetch(`/api/logs/today/${userId}`).then(res => res.json()).then(data => {
      if (data.status === 'success') setTodaysLogs(data.logs);
    });
    fetch(`/api/logs/recent/${userId}`).then(res => res.json()).then(data => {
      if (data.status === 'success') setRecentMeals(data.recent_logs);
    });
    fetch(`/api/weight/history/${userId}`).then(res => res.json()).then(data => {
      if (data.status === 'success') setWeightHistory(data.history);
    });
    fetch(`/api/goal-status/${userId}`).then(res => res.json()).then(data => {
      if (data.status !== 'error') setGoalData(data);
    });
  }, [userId]);

  const monitorVolume = useCallback(() => {
    if (!analyserRef.current || !dataArrayRef.current) return;
    analyserRef.current.getByteFrequencyData(dataArrayRef.current);
    
    let sum = 0;
    for(let i = 0; i < dataArrayRef.current.length; i++) {
      sum += dataArrayRef.current[i];
    }
    const avg = sum / dataArrayRef.current.length;
    setVolume(avg);
    
    animationRef.current = requestAnimationFrame(monitorVolume);
  }, []);

  const activateNeuralLink = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioCtxRef.current = new (window.AudioContext || window.webkitAudioContext)();
      analyserRef.current = audioCtxRef.current.createAnalyser();
      const source = audioCtxRef.current.createMediaStreamSource(stream);
      source.connect(analyserRef.current);
      
      analyserRef.current.fftSize = 256;
      const bufferLength = analyserRef.current.frequencyBinCount;
      dataArrayRef.current = new Uint8Array(bufferLength);
      
      setIsAudioLinked(true);
      monitorVolume();
    } catch (err) {
      console.error("Neural Sync failed", err);
      setIsSecure(false);
    }
  };

  useEffect(() => {
    if (!userId) return;
    fetchDashboardData();
  }, [userId]);

  useEffect(() => {
    return () => {
      if (animationRef.current) cancelAnimationFrame(animationRef.current);
      if (audioCtxRef.current && audioCtxRef.current.state !== 'closed') audioCtxRef.current.close();
    };
  }, []);

  const handleVoiceSubmit = async (text) => {
    if (!text || text.trim() === '') return;
    setIsProcessing(true);
    setAiResponse(null);
    setWarning(null);
    try {
      // Send text to our AI Agent
      const res = await fetch('/api/voice-command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: parseInt(userId), transcribed_text: text, model_name: aiModel })
      });
      const data = await res.json();

      if (data.status === 'success') {
        setAiResponse(data.ai_analysis);
        if (data.warning) setWarning(data.warning);
        fetchDashboardData();
      } else if (data.status === 'error') {
        setWarning(`AI Error: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleManualSubmit = (e) => {
    e.preventDefault();
    setTranscript(manualText);
    handleVoiceSubmit(manualText);
    setManualText('');
  };

  const handleDeleteLog = async (logId) => {
    try {
      const res = await fetch(`/api/logs/${logId}?user_id=${userId}`, { method: 'DELETE' });
      const data = await res.json();
      if (data.status === 'success') {
        fetchDashboardData();
      } else {
        setWarning(`Deletion failed: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleSyncRAG = async () => {
    setIsProcessing(true);
    setWarning(null);
    try {
      const res = await fetch(`/api/sync-cache/${userId}`, { method: 'POST' });
      const data = await res.json();
      if (data.status === 'success') {
        setSyncSuccess(true);
        setTimeout(() => setSyncSuccess(false), 3000);
      } else {
        setWarning(`Sync failed: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
      setWarning('Failed to connect to Neural Sync engine.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleWeightSubmit = async (e) => {
    e.preventDefault();
    if (!newWeightInput) return;
    try {
      const res = await fetch('/api/weight', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: parseInt(userId), weight_kg: parseFloat(newWeightInput) })
      });
      const data = await res.json();
      if (data.status === 'success') {
        setNewWeightInput('');
        fetchDashboardData();
      } else {
        setWarning(`Update failed: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleQuickLog = async (meal) => {
    setIsProcessing(true);
    setWarning(null);
    try {
      const res = await fetch('/api/manual-log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: parseInt(userId),
          food_description: meal.food_description,
          calories: parseFloat(meal.calories),
          protein: parseFloat(meal.protein || 0),
          carbs: parseFloat(meal.carbs || 0),
          fats: parseFloat(meal.fats || 0)
        })
      });
      const data = await res.json();
      if (data.status === 'success') {
        fetchDashboardData();
      } else {
        setWarning(`Quick Log Error: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
      setWarning("Error communicating with server.");
    } finally {
      setIsProcessing(false);
    }
  };

  const handleSetGoal = async (e) => {
    e.preventDefault();
    if (!goalWeightInput || !goalDateInput) return;
    try {
      const res = await fetch('/api/set-goal', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: parseInt(userId),
          target_weight: parseFloat(goalWeightInput),
          target_date: goalDateInput
        })
      });
      const data = await res.json();
      if (data.status === 'success') {
        fetchDashboardData();
        setGoalWeightInput('');
        setGoalDateInput('');
      } else {
        setWarning(`Goal update failed: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleUpdateProfile = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch('/api/update-profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: parseInt(userId),
          gender: profileGender,
          activity_factor: parseFloat(profileActivity),
          body_fat_percentage: profileBfp ? parseFloat(profileBfp) : null
        })
      });
      const data = await res.json();
      if (data.status === 'success') {
        fetchDashboardData();
        setShowSettings(false);
      } else {
        setWarning(`Profile update failed: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleExactSubmit = async (e) => {
    e.preventDefault();
    if (!exactName || !exactCal) return;
    setIsProcessing(true);
    setAiResponse(null);
    setWarning(null);
    try {
      const res = await fetch('/api/manual-log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: parseInt(userId),
          food_description: exactName,
          calories: parseFloat(exactCal),
          protein: parseFloat(exactPro || 0),
          carbs: parseFloat(exactCarb || 0),
          fats: parseFloat(exactFat || 0)
        })
      });
      const data = await res.json();
      if (data.status === 'success') {
        setAiResponse(data.ai_analysis);
        if (data.warning) setWarning(data.warning);
        setExactName(''); setExactCal(''); setExactPro(''); setExactCarb(''); setExactFat('');
        fetchDashboardData();
      } else if (data.status === 'error') {
        setWarning(`Server Error: ${data.message}`);
      }
    } catch (err) {
      console.error(err);
      setWarning("Error communicating with server.");
    } finally {
      setIsProcessing(false);
    }
  };

  // Generate mock chart data based on trajectory logic
  const chartData = trajectoryData ? [
    { day: 'Day 0', weight: trajectoryData.current_weight },
    { day: 'Day 10', weight: trajectoryData.current_weight - ((trajectoryData.current_weight - trajectoryData.projected_weight_30d) * 0.33) },
    { day: 'Day 20', weight: trajectoryData.current_weight - ((trajectoryData.current_weight - trajectoryData.projected_weight_30d) * 0.66) },
    { day: 'Day 30', weight: trajectoryData.projected_weight_30d }
  ] : [];

  return (
    <>
      <header className="fixed top-0 left-0 w-full z-[150] px-6 py-3 glass-panel border-b border-gray-800/50 flex flex-wrap items-center justify-between shadow-lg backdrop-blur-xl">
        <div className="flex items-center gap-6">
          <h1 className="text-xl font-black tracking-tight text-gradient uppercase italic mr-4">GAUCHO.CAL</h1>
          
          <div className="hidden sm:flex items-center gap-2 bg-black/40 px-3 py-1.5 rounded-full border border-gray-800 shadow-inner">
            <Radio size={14} className={`${isAudioLinked ? 'text-accent animate-pulse' : 'text-gray-600'}`} />
            <span className={`text-[10px] font-black tracking-tighter uppercase ${isAudioLinked ? 'text-white' : 'text-gray-600'}`}>
               {isAudioLinked ? 'Uplink Sync' : 'Uplink Offline'}
            </span>
          </div>

          <div className="hidden md:flex items-center gap-3 w-32 lg:w-48">
             <div className="flex-1 h-1.5 bg-gray-900 rounded-full overflow-hidden border border-gray-800">
                <div 
                  className="h-full bg-accent transition-all duration-75 shadow-[0_0_15px_rgba(230,57,70,0.5)]" 
                  style={{ width: `${Math.min(100, volume * sensitivity)}%` }}
                />
             </div>
             <span className="text-[10px] font-black text-gray-500 font-mono">dB</span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {!isAudioLinked && (
             <button 
                onClick={activateNeuralLink}
                className="hidden sm:block bg-accent hover:bg-accent/80 text-white text-[9px] font-black px-4 py-1.5 rounded-lg uppercase tracking-widest transition-all shadow-lg animate-pulse"
             >
                Initialize Mic
             </button>
           )}
           
          <button
            onClick={handleSyncRAG}
            disabled={isProcessing || syncSuccess}
            className={`flex items-center gap-2 text-[10px] uppercase font-black px-3 py-1.5 rounded-lg transition-all shadow-lg ${syncSuccess ? 'bg-green-500/20 text-green-500 border border-green-500/30' : 'bg-gray-800/80 hover:bg-gray-700 text-gray-300 border border-gray-700'}`}
          >
            {syncSuccess ? <Check size={14} /> : <Activity size={14} />}
            <span className="hidden sm:inline">{syncSuccess ? 'Brain Synced' : 'Sync Brain'}</span>
          </button>

          <button
            onClick={() => setShowSettings(true)}
            className="flex items-center justify-center p-2 rounded-lg transition-all bg-gray-800 hover:bg-gray-700 text-gray-300 border border-gray-700"
            title="System Profile & Tuning"
          >
            <User size={16} />
          </button>
        </div>
      </header>

      <div className="min-h-screen pt-24 p-6 max-w-5xl mx-auto flex flex-col gap-6 animate-slide-up">
      {warning && (
        <div className="bg-red-500/10 border border-red-500/50 text-red-400 p-4 rounded-xl flex items-start gap-3">
          <AlertTriangle className="shrink-0" />
          <p className="text-sm font-medium">{warning}</p>
        </div>
      )}

      {/* Main Stats Grid */}
      {trajectoryData && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="glass-panel p-6 relative">
            <div className="text-gray-400 text-sm mb-1 uppercase tracking-wider">Current / Goal</div>
            <div className="text-3xl font-bold text-white flex items-end gap-2">
              {trajectoryData.current_weight.toFixed(1)} <span className="text-lg text-gray-500 font-normal">kg</span>
              <Target size={20} className="text-accent ml-auto mb-1" />
            </div>
            <div className="flex justify-between items-center mt-2">
              <div className="text-sm text-gray-500">Target: {trajectoryData.goal_weight} kg</div>
              <form onSubmit={handleWeightSubmit} className="flex gap-2">
                <input
                  type="number" step="0.1"
                  placeholder="Update (kg)"
                  value={newWeightInput}
                  onChange={(e) => setNewWeightInput(e.target.value)}
                  className="bg-[#1a1a24] border border-gray-700 text-xs rounded px-2 w-24 text-white focus:outline-none focus:border-accent"
                />
                <button type="submit" disabled={!newWeightInput} className="bg-accent text-white text-xs px-2 py-1 rounded disabled:opacity-50">Set</button>
              </form>
            </div>
          </div>

          <div className="glass-panel p-6 border-l-4 border-blue-500">
            <div className="text-gray-400 text-sm mb-1 uppercase tracking-wider font-bold">Maintenance (TDEE)</div>
            <div className="text-3xl font-bold text-white flex items-end gap-2">
              {Math.round(trajectoryData.tdee || trajectoryData.maintenance_calories)} <span className="text-lg text-gray-500 font-normal">kcal</span>
            </div>
            <div className="text-[10px] uppercase font-bold text-gray-500 mt-2">BMR Floor: {Math.round(trajectoryData.maintenance_calories)} kcal</div>
          </div>

          <div className="glass-panel p-6 border-l-4 border-green-500">
            <div className="text-gray-400 text-sm mb-1 uppercase tracking-wider">Projected (30 Days)</div>
            <div className="text-3xl font-bold text-white flex items-end gap-2">
              {trajectoryData.projected_weight_30d.toFixed(1)} <span className="text-lg text-gray-500 font-normal">kg</span>
              <TrendingDown size={20} className="text-green-400 ml-auto mb-1" />
            </div>
          </div>

          <div className="glass-panel p-6 border-l-4 border-accent">
            <div className="text-gray-400 text-sm mb-1 uppercase tracking-wider">30D Avg Intake</div>
            <div className="text-3xl font-bold text-white flex items-end gap-2">
              {Math.round(trajectoryData.average_intake)} <span className="text-lg text-gray-500 font-normal">kcal</span>
            </div>
          </div>
        </div>
      )}

      {/* Goal Intelligence Card */}
      {goalData && goalData.status === 'active' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-slide-up">
          <div className={`lg:col-span-2 glass-panel p-6 border-l-4 ${goalData.is_physically_dangerous ? 'border-red-500 bg-red-500/5' : 'border-accent'}`}>
            <div className="flex justify-between items-start mb-4">
              <div>
                <h3 className="text-white font-black text-lg tracking-tight flex items-center gap-2">
                  <Target size={20} className="text-accent" /> GOAL PURSUIT: {goalData.target_weight}kg by {goalData.target_date}
                </h3>
                <p className="text-[10px] text-gray-500 font-bold uppercase mt-1 tracking-tighter">
                  {goalData.days_remaining} DAYS REMAINING | Recalculated from stable 7-day weight: {goalData.current_stable_weight}kg
                </p>
              </div>
              <div className="text-right">
                <div className={`text-4xl font-black ${goalData.is_physically_dangerous ? 'text-red-500' : 'text-accent'}`}>
                  {Math.round(goalData.intake_target)} <span className="text-xs text-gray-500 tracking-tighter">KCAL/DAY</span>
                </div>
                <div className="text-[10px] font-bold text-gray-500 uppercase">Target Intake to reach goal</div>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800">
                <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Total Deficit Needed</div>
                <div className="text-lg font-black text-white">{Math.abs(Math.round(goalData.weight_to_lose * 7700))} kcal</div>
              </div>
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800">
                <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Required Daily Deficit</div>
                <div className="text-lg font-black text-white text-gradient">{Math.round(goalData.daily_deficit_required)} kcal</div>
              </div>
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800">
                <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Actual Intake (Today)</div>
                <div className="text-lg font-black text-accent">{Math.round(goalData.calories_today)} kcal</div>
              </div>
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800">
                <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Remaining for Goal</div>
                <div className={`text-lg font-black ${goalData.remaining_for_goal < 0 ? 'text-red-500' : 'text-green-500'}`}>
                  {Math.round(goalData.remaining_for_goal)} kcal
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800">
                 <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Est. Body Fat (BFP)</div>
                 <div className="text-lg font-black text-white">{goalData.bfp.toFixed(1)}%</div>
              </div>
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800">
                 <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Physical Fat Mass</div>
                 <div className="text-lg font-black text-white">{((goalData.current_stable_weight * goalData.bfp) / 100).toFixed(1)} kg</div>
              </div>
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800 border-b-2 border-b-red-500/50">
                 <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Max Lipolysis (Limit)</div>
                 <div className="text-lg font-black text-red-400">{Math.round(goalData.mfe)} kcal</div>
              </div>
              <div className="bg-[#1a1a24] p-3 rounded-xl border border-gray-800 border-b-2 border-b-red-500/50">
                 <div className="text-[9px] text-gray-500 font-bold uppercase mb-1">Absolute Intake Floor</div>
                 <div className="text-lg font-black text-red-400">{Math.round(goalData.tdee - goalData.mfe)} kcal</div>
              </div>
            </div>

            {goalData.is_physically_dangerous && (
              <div className="mt-4 p-4 bg-red-950/20 border-l-4 border-l-red-500 rounded flex flex-col gap-2">
                <div className="flex items-center gap-2 text-red-500 font-bold uppercase text-xs tracking-widest">
                  <AlertTriangle size={16} className="animate-pulse" /> NEURAL WARNING: MAX LIPOLYSIS CAPACITY EXCEEDED (DANGER)
                </div>
                <div className="text-[10px] text-gray-300 font-semibold leading-relaxed">
                  Your physical fat mass (<span className="text-white">{goalData.bfp}% BFP</span>) can only sustain a <span className="text-red-400">max daily deficit of {Math.round(goalData.mfe)} kcal</span> before muscle catabolism triggers.
                  Your target requires {Math.round(goalData.daily_deficit_required)} kcal.
                  The system has forcefully throttled your recommendations to protect lean mass.
                </div>
              </div>
            )}
            
            {goalData.bmr_violation && !goalData.is_physically_dangerous && (
              <div className="mt-4 p-3 bg-yellow-950/20 border-l-4 border-l-yellow-500 rounded flex items-center gap-2">
                 <AlertTriangle size={14} className="text-yellow-500" />
                 <p className="text-[10px] text-yellow-400 font-bold uppercase">
                   Warning: Target intake sits below your resting basal baseline ({goalData.bmr} kcal).
                 </p>
              </div>
            )}
          </div>

          <div className="glass-panel p-6 flex flex-col justify-between">
            <div>
              <h3 className="text-white font-bold text-xs uppercase tracking-widest mb-4">Sync Goal Parameters</h3>
              <form onSubmit={handleSetGoal} className="space-y-4">
                <div>
                  <label className="text-[10px] text-gray-500 font-bold uppercase block mb-1">Target Weight (kg)</label>
                  <input
                    type="number" step="0.1"
                    className="w-full bg-[#1a1a24] border border-gray-800 rounded-lg p-2 text-white text-sm focus:border-accent outline-none"
                    value={goalWeightInput}
                    onChange={(e) => setGoalWeightInput(e.target.value)}
                    placeholder="e.g. 75.0"
                  />
                </div>
                <div>
                  <label className="text-[10px] text-gray-500 font-bold uppercase block mb-1">Target Date</label>
                  <input
                    type="date"
                    className="w-full bg-[#1a1a24] border border-gray-800 rounded-lg p-2 text-white text-sm focus:border-accent outline-none text-gray-400"
                    value={goalDateInput}
                    onChange={(e) => setGoalDateInput(e.target.value)}
                  />
                </div>
                <button type="submit" className="w-full bg-accent hover:bg-accent/80 text-white font-black py-3 rounded-lg text-[10px] uppercase tracking-widest transition-all">
                  Synchronize Target
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Graph Section */}
      <div className="glass-panel p-6 h-80 flex flex-col relative w-full overflow-hidden">
        <div className="text-gray-300 font-medium mb-4">30-Day Trajectory Projection</div>
        <div className="flex-1 w-full h-full" style={{ minHeight: '250px' }}>
          <ResponsiveContainer width="100%" height="100%" minWidth={100} minHeight={250}>
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id="colorWeight" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#e63946" stopOpacity={0.8} />
                  <stop offset="95%" stopColor="#e63946" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="day" stroke="#4a4a5e" tick={{ fill: '#a0a0b0', fontSize: 12 }} />
              <YAxis domain={['auto', 'auto']} stroke="#4a4a5e" tick={{ fill: '#a0a0b0', fontSize: 12 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#12121a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
                itemStyle={{ color: '#fff' }}
              />
              <Area type="monotone" dataKey="weight" stroke="#e63946" strokeWidth={3} fillOpacity={1} fill="url(#colorWeight)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Historical Weight Map */}
      {weightHistory.length > 0 && (
        <div className="glass-panel p-6 h-80 flex flex-col relative w-full overflow-hidden animate-slide-up mt-4">
          <div className="flex items-center gap-2 mb-4">
            <LineChartIcon className="text-gray-400" size={20} />
            <h2 className="text-lg font-bold text-white">Historical Weight Map</h2>
          </div>
          <div className="flex-1 w-full h-full" style={{ minHeight: '250px' }}>
            <ResponsiveContainer width="100%" height="100%" minWidth={100} minHeight={250}>
              <LineChart data={weightHistory}>
                <XAxis dataKey="date" stroke="#6b7280" fontSize={10} tickLine={false} axisLine={false} />
                <YAxis domain={['auto', 'auto']} stroke="#6b7280" fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1a1a24', border: '1px solid #374151', borderRadius: '0.5rem', color: '#fff' }}
                  itemStyle={{ color: '#6366f1', fontWeight: 'bold' }}
                />
                <Line type="stepAfter" dataKey="weight" stroke="#6366f1" strokeWidth={3} dot={{ r: 4, fill: "#6366f1", strokeWidth: 0 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Historical Intake Map */}
      {trajectoryData && trajectoryData.daily_aggregates && trajectoryData.daily_aggregates.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-4 animate-slide-up">
          <div className="lg:col-span-2 glass-panel p-6 h-[400px] flex flex-col relative w-full overflow-hidden">
            <div className="flex items-center gap-2 mb-4">
              <Activity className="text-gray-400" size={20} />
              <h2 className="text-lg font-bold text-white">Daily Caloric Distribution</h2>
            </div>
            <div className="flex-1 w-full h-full" style={{ minHeight: '250px' }}>
              <ResponsiveContainer width="100%" height="100%" minWidth={100} minHeight={250}>
                <BarChart data={trajectoryData.daily_aggregates}>
                  <XAxis dataKey="date" stroke="#6b7280" fontSize={10} tickLine={false} axisLine={false} />
                  <YAxis domain={[0, 'auto']} stroke="#6b7280" fontSize={12} tickLine={false} axisLine={false} />
                  <Tooltip
                    cursor={{ fill: '#2a2a35' }}
                    contentStyle={{ backgroundColor: '#1a1a24', border: '1px solid #374151', borderRadius: '0.5rem', color: '#fff' }}
                    itemStyle={{ color: '#e63946', fontWeight: 'bold' }}
                  />
                  <Bar dataKey="calories" fill="#e63946" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="glass-panel p-6 h-[400px] flex flex-col">
            <div className="flex items-center gap-2 mb-4">
              <Calendar className="text-gray-400" size={20} />
              <h2 className="text-lg font-bold text-white">Intake History Ledger</h2>
            </div>
            <div className="flex-1 overflow-y-auto custom-scrollbar pr-2">
              <table className="w-full text-left">
                <thead className="sticky top-0 bg-[#0d0d12] text-xs font-bold text-gray-500 uppercase tracking-widest border-b border-gray-800">
                  <tr>
                    <th className="py-2 pb-3">Date</th>
                    <th className="py-2 pb-3 text-right">Calories</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-800/50">
                  {trajectoryData.daily_aggregates.slice().reverse().map((row, idx) => (
                    <tr key={idx} className="text-sm hover:bg-white/5 transition-colors">
                      <td className="py-3 text-gray-400 font-mono italic">{row.date}</td>
                      <td className="py-3 text-right font-bold text-gray-200">{row.calories.toFixed(0)} kcal</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Intakes Ledger */}
      <div className="glass-panel p-6 animate-slide-up mt-4">
        <div className="flex justify-between items-end border-b border-gray-800/50 pb-4 mb-4">
          <h2 className="text-lg font-bold text-white">Today's Caloric Stack</h2>
          <div className="text-right">
            <div className="text-2xl font-bold text-accent">
              {todaysLogs.reduce((acc, log) => acc + log.calories, 0).toFixed(0)} kcal
            </div>
            <div className="text-xs font-semibold text-gray-500 mt-1 flex gap-3 justify-end">
              <span className="text-blue-400/80">{todaysLogs.reduce((acc, log) => acc + log.protein, 0).toFixed(0)}g P</span>
              <span className="text-yellow-400/80">{todaysLogs.reduce((acc, log) => acc + log.carbs, 0).toFixed(0)}g C</span>
              <span className="text-red-400/80">{todaysLogs.reduce((acc, log) => acc + log.fats, 0).toFixed(0)}g F</span>
            </div>
          </div>
        </div>

        {todaysLogs.length === 0 ? (
          <div className="text-gray-500 text-sm text-center py-4">No meals added to the stack today.</div>
        ) : (
          <div className="flex flex-col gap-3">
            {todaysLogs.map((log) => (
              <div key={log.id} className="flex items-center justify-between bg-[#1a1a24] border border-gray-800/50 p-4 rounded-lg">
                <div>
                  <h3 className="font-semibold text-gray-200">{log.food_description}</h3>
                  <div className="text-xs text-gray-500 mt-1 flex gap-3">
                    <span>{log.protein.toFixed(1)}g P</span>
                    <span>{log.carbs.toFixed(1)}g C</span>
                    <span>{log.fats.toFixed(1)}g F</span>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="font-bold text-accent">{log.calories.toFixed(0)} kcal</span>
                  <button onClick={() => handleDeleteLog(log.id)} className="text-gray-600 hover:text-red-500 transition-colors p-1" title="Redact Meal">
                    <Trash2 size={18} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Rapid Auto-Log Carousel */}
      <div className="glass-panel p-6 animate-slide-up mt-4">
        <h2 className="text-lg font-bold text-white border-b border-gray-800/50 pb-2 mb-4">Recent Meals</h2>
        {recentMeals.length === 0 ? (
          <div className="text-gray-500 text-sm text-center py-2">No historical meals physically logged yet.</div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {recentMeals.map((meal, idx) => (
              <button
                key={idx}
                onClick={() => handleQuickLog(meal)}
                className="bg-[#1a1a24] hover:bg-accent hover:border-accent border border-gray-700 transition-colors text-xs text-gray-300 hover:text-[white] px-4 py-2 rounded-full font-medium"
                title={`P: ${meal.protein}g | C: ${meal.carbs}g | F: ${meal.fats}g`}
              >
                {meal.food_description} ({meal.calories} kcal)
              </button>
            ))}
          </div>
        )}
      </div>



        {/* Database Bypass Interface */}
        <div className="mt-8 w-full max-w-lg">
          <div className="relative flex items-center">
            <div className="border-t border-gray-800 flex-grow"></div>
            <span className="px-4 text-xs text-gray-500 uppercase tracking-widest bg-transparent">Or hardcode macros</span>
            <div className="border-t border-gray-800 flex-grow"></div>
          </div>

          <form onSubmit={handleExactSubmit} className="mt-4 flex flex-col gap-3 animate-slide-up">
            <input
              type="text" required placeholder="Meal Name (e.g., Whey Protein)" value={exactName} onChange={(e) => setExactName(e.target.value)}
              className="w-full bg-[#1a1a24] border border-gray-700 rounded-lg px-4 py-2 text-white text-sm focus:outline-none focus:border-accent"
            />
            <div className="flex gap-2">
              <input
                type="number" required placeholder="Kcal" value={exactCal} onChange={(e) => setExactCal(e.target.value)}
                className="w-1/4 bg-[#1a1a24] border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-accent"
              />
              <input
                type="number" placeholder="Protein (g)" value={exactPro} onChange={(e) => setExactPro(e.target.value)}
                className="w-1/4 bg-[#1a1a24] border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-accent"
              />
              <input
                type="number" placeholder="Carbs (g)" value={exactCarb} onChange={(e) => setExactCarb(e.target.value)}
                className="w-1/4 bg-[#1a1a24] border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-accent"
              />
              <input
                type="number" placeholder="Fats (g)" value={exactFat} onChange={(e) => setExactFat(e.target.value)}
                className="w-1/4 bg-[#1a1a24] border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-accent"
              />
            </div>
            <button
              type="submit"
              disabled={isProcessing || !exactName || !exactCal}
              className="mt-1 w-full bg-transparent border border-accent text-accent hover:bg-accent hover:text-white font-medium px-4 py-2 rounded-lg text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Direct DB Insert
            </button>
          </form>
        </div>

        {aiResponse && (
          <div className="mt-6 glass-panel p-6 w-full max-w-lg border-l-4 border-l-accent animate-slide-up">
            <h3 className="text-white font-semibold mb-3">AI Breakdown</h3>
            <div className="space-y-2">
              {aiResponse.items?.map((item, idx) => (
                <div key={idx} className="flex justify-between text-sm">
                  <span className="text-gray-300">{item.name}</span>
                  <span className="text-white font-medium">{item.calories} kcal</span>
                </div>
              ))}
              <div className="border-t border-gray-800 pt-2 mt-2 flex justify-between font-bold">
                <span className="text-gray-400">Total Registered</span>
                <span className="text-accent">{aiResponse.total_calories} kcal</span>
              </div>
            </div>
          </div>
        )}

      </div>

      <HarvesterVoice 
        userId={userId} 
        onActionComplete={fetchDashboardData} 
        volume={volume}
        sensitivity={sensitivity}
        isAudioLinked={isAudioLinked}
        activateNeuralLink={activateNeuralLink}
      />
      
      {/* Unified Settings Modal */}
      {showSettings && (
        <div className="fixed inset-0 z-[200] bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
           <div className="glass-panel w-full max-w-md p-6 border-accent/20">
              <div className="flex justify-between items-center mb-6 border-b border-gray-800 pb-4">
                 <h2 className="text-lg font-black text-white uppercase tracking-widest flex items-center gap-2">
                    <Sliders size={20} className="text-accent" /> System Config
                 </h2>
                 <button onClick={() => setShowSettings(false)} className="text-gray-500 hover:text-white"><X size={20} /></button>
              </div>
              
              <form onSubmit={handleUpdateProfile} className="space-y-6">
                 {/* Bio Section */}
                 <div>
                    <h3 className="text-[10px] text-accent font-black uppercase tracking-widest mb-3">Biological Profile</h3>
                    <div className="space-y-4">
                       <div>
                          <label className="text-[10px] text-gray-500 font-bold uppercase block mb-1">Biological System</label>
                          <select value={profileGender} onChange={(e) => setProfileGender(e.target.value)} className="w-full bg-[#1a1a24] border border-gray-700 text-white rounded-lg p-2 text-sm focus:border-accent outline-none">
                             <option value="male">Male</option>
                             <option value="female">Female</option>
                          </select>
                       </div>
                       
                       <div>
                          <label className="text-[10px] text-gray-500 font-bold uppercase block mb-1">Physical Activity Factor</label>
                          <select value={profileActivity} onChange={(e) => setProfileActivity(e.target.value)} className="w-full bg-[#1a1a24] border border-gray-700 text-white rounded-lg p-2 text-sm focus:border-accent outline-none">
                             <option value="1.2">1.2 (Sedentary)</option>
                             <option value="1.375">1.375 (Lightly Active)</option>
                             <option value="1.55">1.55 (Moderately Active)</option>
                             <option value="1.725">1.725 (Very Active)</option>
                             <option value="1.9">1.9 (Extra Active)</option>
                          </select>
                       </div>
                       
                       <div>
                          <label className="text-[10px] text-gray-500 font-bold uppercase block mb-1">Body Fat Override %</label>
                          <input type="number" step="0.1" placeholder="Auto-Calculate" value={profileBfp} onChange={(e) => setProfileBfp(e.target.value)} className="w-full bg-[#1a1a24] border border-gray-700 text-white rounded-lg p-2 text-sm focus:border-accent outline-none" />
                       </div>
                    </div>
                 </div>

                 {/* Neural Section */}
                 <div className="pt-4 border-t border-gray-800">
                    <h3 className="text-[10px] text-accent font-black uppercase tracking-widest mb-3">Neural Tuning</h3>
                    <div className="space-y-4">
                       <div>
                          <div className="flex justify-between items-center mb-1">
                            <label className="text-[10px] text-gray-500 font-bold uppercase">Mic Sensitivity Gain</label>
                            <span className="text-xs text-accent font-black">{sensitivity.toFixed(1)}x</span>
                          </div>
                          <input 
                            type="range" min="1" max="5" step="0.1"
                            value={sensitivity}
                            onChange={(e) => setSensitivity(parseFloat(e.target.value))}
                            className="w-full h-1 bg-gray-800 rounded-lg appearance-none cursor-pointer accent-accent"
                          />
                          <p className="text-[8px] text-gray-600 mt-1 italic">Boosts quiet signals for distant tracking.</p>
                       </div>
                    </div>
                 </div>
                 
                 <div className="pt-4 border-t border-gray-800">
                    <button type="submit" className="w-full bg-accent hover:bg-accent/80 text-white font-black py-3 rounded-xl text-[10px] uppercase tracking-widest transition-all">Save & Synchronize</button>
                 </div>
              </form>
           </div>
        </div>
      )}
      
      {/* Insecure Warning Block */}
      {!isSecure && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-md z-[300] flex items-center justify-center p-6">
          <div className="max-w-sm glass-panel border border-red-900/30 p-8 text-center bg-red-950/20 shadow-2xl">
             <ShieldAlert size={48} className="text-red-500 mx-auto mb-6 animate-pulse" />
             <h2 className="text-white font-black text-xl uppercase tracking-tighter mb-4">Neural Shield Blocked</h2>
             <p className="text-gray-400 text-xs leading-relaxed mb-6">
                Your browser is blocking the Microphone because you are accessing from an insecure network IP. 
             </p>
             <div className="bg-black/50 p-4 rounded-lg border border-gray-800 text-[10px] text-left text-gray-400 font-mono space-y-2 mb-6">
                <p>1. Open <span className="text-accent underline font-bold italic">chrome://flags</span></p>
                <p>2. Search for <span className="text-white font-bold">"Insecure origins"</span></p>
                <p>3. Add your IP and set to ENABLED</p>
             </div>
             <button onClick={() => window.location.reload()} className="w-full bg-red-600 text-white font-black py-4 rounded-xl uppercase tracking-widest text-[10px]">Retry Neural Connection</button>
          </div>
        </div>
      )}
    </>
  );
};

export default Dashboard;
