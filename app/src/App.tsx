import { useState, useEffect } from "react";
import { invoke } from "@tauri-apps/api/core";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, AreaChart, Area } from "recharts";
import { Battery, Clock, Activity } from "lucide-react";

interface AppUsage {
  name: string;
  duration: number; // seconds
}

interface BatteryLog {
  timestamp: string;
  level: number;
}

function App() {
  const [usage, setUsage] = useState<AppUsage[]>([]);
  const [battery, setBattery] = useState<BatteryLog[]>([]);

  const refreshData = async () => {
    try {
      const usageData: Array<[string, number]> = await invoke("get_usage_today");
      // Transform tuple to object
      const formattedUsage = usageData.map(([name, duration]) => ({
        name,
        duration: duration / 3600 // Convert to hours
      })).slice(0, 7); // Top 7
      setUsage(formattedUsage);

      const batteryData: BatteryLog[] = await invoke("get_battery_history");
      setBattery(batteryData);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    refreshData();
    const interval = setInterval(refreshData, 5000); // Poll local DB every 5s (instant UI update)
    return () => clearInterval(interval);
  }, []);

  const totalHours = usage.reduce((acc, curr) => acc + curr.duration, 0).toFixed(1);
  const topApp = usage.length > 0 ? usage[0].name : "None";

  return (
    <div className="min-h-screen bg-slate-950 text-white p-8 font-sans selection:bg-blue-500 selection:text-white">
      <header className="mb-8 flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">
            Digital Wellbeing
          </h1>
          <p className="text-slate-400">Track your digital life</p>
        </div>
        <div className="bg-slate-900 px-4 py-2 rounded-full border border-slate-800 flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
          <span className="text-sm font-medium">Tracking Active</span>
        </div>
      </header>

      {/* Grid Layout */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">

        {/* Card 1: Screen Time */}
        <div className="bg-slate-900/50 backdrop-blur border border-slate-800 p-6 rounded-2xl hover:border-slate-700 transition-colors group">
          <div className="flex items-start justify-between mb-4">
            <div className="p-3 bg-blue-500/10 rounded-xl text-blue-400 group-hover:bg-blue-500/20 transition-colors">
              <Clock size={24} />
            </div>
            <span className="text-xs text-slate-500 font-mono">TODAY</span>
          </div>
          <div className="text-4xl font-bold mb-1">{totalHours} <span className="text-lg text-slate-500 font-normal">hrs</span></div>
          <div className="text-sm text-slate-400">Total Screen Time</div>
        </div>

        {/* Card 2: Top App */}
        <div className="bg-slate-900/50 backdrop-blur border border-slate-800 p-6 rounded-2xl hover:border-slate-700 transition-colors group">
          <div className="flex items-start justify-between mb-4">
            <div className="p-3 bg-emerald-500/10 rounded-xl text-emerald-400 group-hover:bg-emerald-500/20 transition-colors">
              <Activity size={24} />
            </div>
            <span className="text-xs text-slate-500 font-mono">FOCUS</span>
          </div>
          <div className="text-2xl font-bold mb-1 truncate">{topApp}</div>
          <div className="text-sm text-slate-400">Most Used App</div>
        </div>

        {/* Card 3: Battery */}
        <div className="bg-slate-900/50 backdrop-blur border border-slate-800 p-6 rounded-2xl hover:border-slate-700 transition-colors group">
          <div className="flex items-start justify-between mb-4">
            <div className="p-3 bg-yellow-500/10 rounded-xl text-yellow-400 group-hover:bg-yellow-500/20 transition-colors">
              <Battery size={24} />
            </div>
            <span className="text-xs text-slate-500 font-mono">POWER</span>
          </div>
          {/* Mini Chart */}
          <div className="h-16">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={battery}>
                <defs>
                  <linearGradient id="colorLevel" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#eab308" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#eab308" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <Area type="monotone" dataKey="level" stroke="#eab308" fillOpacity={1} fill="url(#colorLevel)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="text-sm text-slate-400 mt-2">Battery Trend</div>
        </div>
      </div>

      {/* Main Charts Area */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-slate-900/50 border border-slate-800 p-6 rounded-2xl">
          <h2 className="text-xl font-semibold mb-6">Top Apps</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={usage} layout="vertical" margin={{ left: 20 }}>
                <XAxis type="number" hide />
                <YAxis dataKey="name" type="category" width={100} stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', borderColor: '#334155', borderRadius: '8px' }}
                  itemStyle={{ color: '#fff' }}
                  formatter={(value: number) => [`${value.toFixed(2)} hrs`, 'Duration']}
                />
                <Bar dataKey="duration" fill="#3b82f6" radius={[0, 4, 4, 0]} barSize={20} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-slate-900/50 border border-slate-800 p-6 rounded-2xl">
          <h2 className="text-xl font-semibold mb-6">Notifications</h2>
          <div className="space-y-4">
            <div className="p-3 rounded-lg bg-slate-800/50 border border-slate-700 flex gap-3 items-center">
              <div className="w-2 h-2 rounded-full bg-blue-400"></div>
              <p className="text-sm text-slate-300">You've used <span className="text-white font-medium">Visual Studio Code</span> for 4 hours today.</p>
            </div>
            <div className="p-3 rounded-lg bg-slate-800/50 border border-slate-700 flex gap-3 items-center">
              <div className="w-2 h-2 rounded-full bg-yellow-400"></div>
              <p className="text-sm text-slate-300">Battery dropped by 20% in the last hour.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
