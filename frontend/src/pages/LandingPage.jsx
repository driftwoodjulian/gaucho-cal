import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Lock, User, Activity, ArrowRight, ShieldCheck, Zap } from 'lucide-react';

const LandingPage = () => {
  const navigate = useNavigate();
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({
    name: '',
    username: '',
    password: '',
    age: '',
    height_cm: '',
    weight_kg: '',
    goal_weight_kg: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const existingUser = localStorage.getItem('user_id');
    if (existingUser) {
      navigate('/dashboard');
    }
  }, [navigate]);

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
    setError('');
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const response = await fetch('/api/signup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: formData.name,
          username: formData.username,
          password: formData.password,
          age: parseInt(formData.age),
          height_cm: parseFloat(formData.height_cm),
          weight_kg: parseFloat(formData.weight_kg),
          goal_weight_kg: parseFloat(formData.goal_weight_kg)
        })
      });
      const data = await response.json();
      if (data.status === 'success') {
        localStorage.setItem('user_id', data.user_id);
        navigate('/dashboard');
      } else {
        setError(data.message || "Signup failed. Try a different username.");
      }
    } catch (err) {
      setError("Neural link failure. Is the server online?");
    }
    setLoading(false);
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const response = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: formData.username,
          password: formData.password
        })
      });
      const data = await response.json();
      if (data.status === 'success') {
        localStorage.setItem('user_id', data.user_id);
        navigate('/dashboard');
      } else {
        setError(data.message || "Invalid credentials, master.");
      }
    } catch (err) {
      setError("Neural link failure. Connection refused.");
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-[#0a0a0f] relative overflow-hidden">
      {/* Abstract Background Glows */}
      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-accent/10 blur-[120px] rounded-full" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-blue-500/5 blur-[120px] rounded-full" />

      <div className="z-10 w-full max-w-md animate-slide-up">
        <div className="flex flex-col items-center mb-8">
          <div className="w-16 h-16 bg-accent/20 rounded-2xl flex items-center justify-center border border-accent/30 shadow-[0_0_30px_rgba(230,57,70,0.2)] mb-4">
            <Activity size={32} className="text-accent" />
          </div>
          <h1 className="text-4xl font-black tracking-tighter text-white uppercase italic">Gaucho<span className="text-accent">.</span>Cal</h1>
          <p className="text-[10px] text-gray-500 font-bold uppercase tracking-[0.3em] mt-2 italic">Neural Intake Engine v2.5</p>
        </div>

        <div className="glass-panel p-8 border border-gray-800/50 shadow-2xl relative">
          <div className="flex gap-4 mb-8 border-b border-gray-800 pb-4">
            <button 
              onClick={() => { setIsLogin(true); setError(''); }}
              className={`text-xs font-black uppercase tracking-widest transition-all ${isLogin ? 'text-accent border-b-2 border-accent pb-4 mb-[-17px]' : 'text-gray-500 hover:text-gray-300'}`}
            >
              Sign In
            </button>
            <button 
              onClick={() => { setIsLogin(false); setError(''); }}
              className={`text-xs font-black uppercase tracking-widest transition-all ${!isLogin ? 'text-accent border-b-2 border-accent pb-4 mb-[-17px]' : 'text-gray-500 hover:text-gray-300'}`}
            >
              New Profile
            </button>
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/30 text-red-400 p-3 rounded-lg text-[10px] font-bold uppercase mb-6 animate-pulse">
              {error}
            </div>
          )}

          <form onSubmit={isLogin ? handleLogin : handleSignup} className="space-y-4">
            {!isLogin && (
              <div className="animate-fade-in">
                <label className="block text-[9px] uppercase tracking-widest font-black text-gray-500 mb-1">Full Name</label>
                <div className="relative">
                  <User size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-600" />
                  <input 
                    name="name" required placeholder="Master Name"
                    className="w-full bg-[#12121a] border border-gray-800 rounded-xl p-3 pl-10 text-white text-sm focus:outline-none focus:border-accent transition-all"
                    onChange={handleChange} 
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-[9px] uppercase tracking-widest font-black text-gray-500 mb-1">Neural Username</label>
              <div className="relative">
                <Zap size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-600" />
                <input 
                  name="username" required placeholder="e.g. julian_01"
                  className="w-full bg-[#12121a] border border-gray-800 rounded-xl p-3 pl-10 text-white text-sm focus:outline-none focus:border-accent transition-all"
                  onChange={handleChange} 
                />
              </div>
            </div>

            <div>
              <label className="block text-[9px] uppercase tracking-widest font-black text-gray-500 mb-1">Access Key</label>
              <div className="relative">
                <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-600" />
                <input 
                  type="password" name="password" required placeholder="••••••••"
                  className="w-full bg-[#12121a] border border-gray-800 rounded-xl p-3 pl-10 text-white text-sm focus:outline-none focus:border-accent transition-all"
                  onChange={handleChange} 
                />
              </div>
            </div>

            {!isLogin && (
              <div className="grid grid-cols-2 gap-4 animate-fade-in">
                <div>
                  <label className="block text-[9px] uppercase tracking-widest font-black text-gray-500 mb-1">Age</label>
                  <input type="number" name="age" required className="w-full bg-[#12121a] border border-gray-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-accent" onChange={handleChange} />
                </div>
                <div>
                  <label className="block text-[9px] uppercase tracking-widest font-black text-gray-500 mb-1">Height (cm)</label>
                  <input type="number" step="0.1" name="height_cm" required className="w-full bg-[#12121a] border border-gray-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-accent" onChange={handleChange} />
                </div>
                <div>
                  <label className="block text-[9px] uppercase tracking-widest font-black text-gray-500 mb-1">Weight (kg)</label>
                  <input type="number" step="0.1" name="weight_kg" required className="w-full bg-[#12121a] border border-gray-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-accent" onChange={handleChange} />
                </div>
                <div>
                  <label className="block text-[9px] uppercase tracking-widest font-black text-gray-500 mb-1">Goal (kg)</label>
                  <input type="number" step="0.1" name="goal_weight_kg" required className="w-full bg-[#12121a] border border-gray-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-accent" onChange={handleChange} />
                </div>
              </div>
            )}

            <button 
              type="submit" 
              disabled={loading}
              className="w-full mt-6 bg-accent text-white font-black uppercase tracking-widest rounded-xl p-4 shadow-[0_10px_30px_rgba(230,57,70,0.3)] hover:shadow-[0_15px_40px_rgba(230,57,70,0.5)] transition-all duration-500 flex items-center justify-center gap-2 group"
            >
              {loading ? (
                <Activity size={20} className="animate-spin" />
              ) : (
                <>
                  {isLogin ? "Synchronize Session" : "Initialize Trajectory"}
                  <ArrowRight size={18} className="group-hover:translate-x-1 transition-transform" />
                </>
              )}
            </button>
          </form>

          {isLogin && (
            <div className="mt-8 pt-8 border-t border-gray-800/50">
               <div className="flex items-center gap-3 text-gray-600">
                  <ShieldCheck size={20} className="text-gray-700" />
                  <p className="text-[9px] font-bold uppercase tracking-tight leading-relaxed">
                    Neural encryption active. All credentials are salted and hashed on the host machine.
                  </p>
               </div>
            </div>
          )}
        </div>
        
        <p className="text-center mt-8 text-[10px] text-gray-600 font-bold uppercase tracking-widest">
           Established by Jorge - Verified Neural Cluster
        </p>
      </div>
    </div>
  );
};

export default LandingPage;
