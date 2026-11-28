import React, { useEffect, useState } from 'react';
import { BrainCircuit } from 'lucide-react';
import { apiRequest } from '../api/client';

export default function MlPage() {
  const [ml, setMl] = useState(null);
  const [subject, setSubject] = useState('Algorithms');
  const [minutes, setMinutes] = useState(45);

  const load = () => apiRequest('/ml/analyze').then(setMl).catch(() => {});
  useEffect(() => { load(); }, []);

  const logSession = async (e) => {
    e.preventDefault();
    await apiRequest('/study-sessions', {
      method: 'POST',
      body: { subject, duration_minutes: Number(minutes), activity_type: 'review' },
    });
    load();
  };

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <BrainCircuit className="w-7 h-7 text-violet-400" />
          <div>
            <h3 className="text-base font-bold text-white">Scikit-learn Performance Predictor</h3>
            <p className="text-xs text-slate-400">{ml?.model_name || 'RandomForestRegressor'}</p>
          </div>
        </div>
        {ml && (
          <div className="flex gap-4 text-xs">
            <div className="px-3 py-2 rounded-xl bg-[#090e22] border border-slate-800">
              <span className="text-slate-400">MAE: </span>
              <span className="text-emerald-400 font-bold">{ml.metrics.mae}</span>
            </div>
            <div className="px-3 py-2 rounded-xl bg-[#090e22] border border-slate-800">
              <span className="text-slate-400">R² Score: </span>
              <span className="text-blue-400 font-bold">{ml.metrics.r2_score}</span>
            </div>
            <div className="px-3 py-2 rounded-xl bg-[#090e22] border border-slate-800">
              <span className="text-slate-400">Samples: </span>
              <span className="text-violet-300 font-bold">{ml.metrics.training_samples}</span>
            </div>
          </div>
        )}
      </div>

      <form onSubmit={logSession} className="glass-card rounded-2xl p-5 flex flex-wrap gap-3 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Log Study Subject</label>
          <input value={subject} onChange={(e) => setSubject(e.target.value)} className="px-3 py-2 rounded-xl bg-[#090e22] border border-slate-700 text-sm" />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Minutes</label>
          <input type="number" min="5" max="300" value={minutes} onChange={(e) => setMinutes(e.target.value)} className="px-3 py-2 rounded-xl bg-[#090e22] border border-slate-700 text-sm w-28" />
        </div>
        <button type="submit" className="px-5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-sm font-semibold">
          Log Study Session & Re-train ML
        </button>
      </form>

      <div className="glass-card rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-4">Subject Predictions</h3>
        {!ml?.subjects?.length ? (
          <p className="text-xs text-slate-400">Log a study session or complete a quiz to see per-subject ML predictions.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {ml.subjects.map((s) => (
              <div key={s.subject} className="p-4 rounded-xl bg-[#090e22] border border-slate-800 space-y-1.5">
                <div className="flex justify-between items-center">
                  <span className="font-semibold text-sm text-white">{s.subject}</span>
                  <span className={`text-[10px] px-2 py-0.5 rounded-full ${s.is_weak ? 'bg-rose-500/20 text-rose-300' : 'bg-emerald-500/20 text-emerald-300'}`}>
                    {s.is_weak ? 'Weak' : 'On Track'}
                  </span>
                </div>
                <div className="text-xs text-slate-400">Current Avg: {s.avg_score}% • Study: {s.study_hours}h</div>
                <div className="text-xs text-violet-300 font-semibold">Predicted Next Score: {s.predicted_next_score}%</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
