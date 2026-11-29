import React from 'react';
import { AlertTriangle, CheckCircle2, Cpu, Terminal } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function OllamaStatusBanner({ status, onRefresh }) {
  const { user, updateModel } = useAuth();
  if (!status) return null;

  return (
    <div className={`glass-card rounded-2xl p-4 mb-6 border ${status.service_running ? 'border-emerald-500/30' : 'border-amber-500/40'}`}>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          {status.service_running ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
          ) : (
            <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0" />
          )}
          <div>
            <p className="text-sm font-semibold text-white">
              {status.service_running
                ? `Local Ollama Active (${status.available_models.length} model${status.available_models.length === 1 ? '' : 's'} ready)`
                : 'Local Ollama Service Unavailable'}
            </p>
            <p className="text-xs text-slate-400">
              {status.error || '100% local inference — zero API keys, zero cloud calls.'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {status.available_models.filter((m) => !m.toLowerCase().includes('embed')).length > 0 && (
            <div className="flex items-center gap-2 bg-[#0a0f24] px-3 py-1.5 rounded-xl border border-indigo-500/30">
              <Cpu className="w-4 h-4 text-indigo-400" />
              <select
                value={
                  user?.preferred_model && !user.preferred_model.toLowerCase().includes('embed')
                    ? user.preferred_model
                    : status.available_models.find((m) => !m.toLowerCase().includes('embed')) || 'qwen2.5:3b'
                }
                onChange={(e) => updateModel(e.target.value)}
                className="bg-transparent text-xs text-slate-100 focus:outline-none"
              >
                {status.available_models
                  .filter((m) => !m.toLowerCase().includes('embed'))
                  .map((m) => (
                    <option key={m} value={m} className="bg-[#0b1023]">{m}</option>
                  ))}
              </select>
            </div>
          )}
          <button
            onClick={onRefresh}
            className="text-xs px-3 py-1.5 rounded-xl bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-200 border border-indigo-500/30 transition"
          >
            Re-check
          </button>
        </div>
      </div>

      {status.missing_models?.length > 0 && (
        <div className="mt-3 pt-3 border-t border-slate-800/80 grid grid-cols-1 md:grid-cols-3 gap-2">
          {status.missing_models.map((m) => (
            <div key={m.name} className="bg-[#070b18] rounded-xl p-2.5 border border-slate-800 text-xs">
              <div className="font-medium text-amber-300">{m.name} ({m.role})</div>
              <div className="text-slate-400 mt-0.5">{m.note}</div>
              <div className="mt-1.5 flex items-center gap-1.5 font-mono text-[11px] text-indigo-300 bg-black/50 px-2 py-1 rounded">
                <Terminal className="w-3 h-3 shrink-0" />
                <span>{m.pull_command}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
