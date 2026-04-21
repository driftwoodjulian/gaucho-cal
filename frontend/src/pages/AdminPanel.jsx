import React, { useEffect, useState } from 'react';

const AdminPanel = () => {
  const [logs, setLogs] = useState([]);

  useEffect(() => {
    // In a real app this would fetch real logs
    // Mocking for the current build to show UI
    setLogs([
      { id: 1, user: 'Jorge', endpoint: '/api/voice-command', ip: '192.168.1.1', time: new Date().toLocaleTimeString(), action: 'HTTP_POST_200' },
      { id: 2, user: 'Jorge', endpoint: '/api/trajectory/1', ip: '192.168.1.1', time: new Date().toLocaleTimeString(), action: 'HTTP_GET_200' }
    ]);
  }, []);

  const killSession = (id) => {
    alert(`Session ${id} killed.`);
    setLogs(logs.filter(log => log.id !== id));
  };

  return (
    <div className="min-h-screen p-8 max-w-6xl mx-auto flex flex-col gap-6 animate-slide-up">
      <header className="flex justify-between items-center glass-panel p-4">
        <h1 className="text-xl font-bold tracking-tight text-white">ADMIN // SYSTEM MONITOR</h1>
      </header>
      
      <div className="glass-panel overflow-hidden">
        <table className="w-full text-left text-sm text-gray-400">
          <thead className="bg-[#12121a] text-xs uppercase font-medium text-gray-500 border-b border-gray-800">
            <tr>
              <th className="px-6 py-4">ID</th>
              <th className="px-6 py-4">User</th>
              <th className="px-6 py-4">Endpoint</th>
              <th className="px-6 py-4">IP Address</th>
              <th className="px-6 py-4">Action</th>
              <th className="px-6 py-4">Time</th>
              <th className="px-6 py-4 text-right">Controls</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log, idx) => (
              <tr key={log.id} className="border-b border-gray-800 hover:bg-[#1a1a24] transition-colors">
                <td className="px-6 py-4 text-white">#{log.id}</td>
                <td className="px-6 py-4">{log.user}</td>
                <td className="px-6 py-4 font-mono text-xs">{log.endpoint}</td>
                <td className="px-6 py-4">{log.ip}</td>
                <td className="px-6 py-4 text-accent">{log.action}</td>
                <td className="px-6 py-4">{log.time}</td>
                <td className="px-6 py-4 text-right">
                  <button onClick={() => killSession(log.id)} className="text-xs bg-red-500/10 text-red-500 px-3 py-1 rounded hover:bg-red-500 hover:text-white transition-colors">
                    KILL
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default AdminPanel;
