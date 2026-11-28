import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  LayoutDashboard,
  Layers,
  FlaskConical,
  Activity,
  AlertTriangle,
  FileText,
  ShieldCheck,
} from 'lucide-react';

export const RootLayout: React.FC = () => {
  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/applications', label: 'Architecture', icon: Layers },
    { to: '/tests', label: 'Test Workflows', icon: Activity },
    { to: '/experiments', label: 'Chaos Lab', icon: FlaskConical },
    { to: '/findings', label: 'Findings & RCA', icon: AlertTriangle },
    { to: '/reports', label: 'Resilience Reports', icon: FileText },
  ];

  return (
    <div className="flex h-screen bg-[#050811] text-slate-100 overflow-hidden font-sans">
      {/* Sidebar Navigation */}
      <aside className="w-64 border-r border-slate-800/80 bg-slate-950/70 backdrop-blur-md flex flex-col justify-between p-4">
        <div>
          {/* Logo */}
          <div className="flex items-center gap-3 px-3 py-4 mb-6">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <ShieldCheck className="w-5 h-5 text-white" />
            </div>
            <div>
              <span className="font-bold text-base tracking-tight text-white block">CHAOS-INTEL</span>
              <span className="text-[10px] uppercase tracking-wider text-cyan-400 font-mono">Autonomous Resilience</span>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-blue-600/20 text-cyan-400 border border-blue-500/30'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/50'
                    }`
                  }
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </NavLink>
              );
            })}
          </nav>
        </div>

        {/* System Status Indicator */}
        <div className="glass-panel p-3 rounded-lg text-xs space-y-2 text-slate-400">
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Worker Cluster</span>
            <span className="flex items-center gap-1.5 text-emerald-400 font-mono">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              ONLINE
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Watchdog</span>
            <span className="text-cyan-400 font-mono">ACTIVE (300s)</span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto p-8">
        <Outlet />
      </main>
    </div>
  );
};
