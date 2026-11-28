import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Award, BookOpen, Clock, FileText, Sparkles, TrendingDown } from 'lucide-react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiRequest } from '../api/client';

export default function DashboardPage() {
  const [data, setData] = useState(null);

  useEffect(() => {
    apiRequest('/dashboard').then(setData).catch(() => {});
  }, []);

  if (!data) {
    return <div className="text-slate-400 text-sm">Loading dashboard analytics from database...</div>;
  }

  const cards = [
    { label: 'Total Study Hours', value: `${data.stats.total_study_hours}h`, icon: Clock, color: 'text-blue-400' },
    { label: 'Completed Quizzes', value: data.stats.completed_quizzes, icon: BookOpen, color: 'text-violet-400' },
    { label: 'Average Score', value: `${data.stats.average_score}%`, icon: Award, color: 'text-emerald-400' },
    { label: 'PDFs Indexed', value: data.stats.documents_indexed, icon: FileText, color: 'text-amber-400' },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c, idx) => (
          <motion.div
            key={c.label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.05 }}
            className="glass-card rounded-2xl p-5"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">{c.label}</span>
              <c.icon className={`w-5 h-5 ${c.color}`} />
            </div>
            <div className="text-2xl font-bold text-white mt-2">{c.value}</div>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-card rounded-2xl p-6">
          <h3 className="text-sm font-semibold text-white mb-4">Weekly Study Hours</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.weekly_analytics}>
                <XAxis dataKey="day" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: '#0b1023', borderColor: '#6366f1', borderRadius: 12 }} />
                <Bar dataKey="hours" fill="#8b5cf6" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2">
            <TrendingDown className="w-4 h-4 text-rose-400" />
            <h3 className="text-sm font-semibold text-white">Weak Subjects & Focus</h3>
          </div>
          {data.weak_subjects.length === 0 ? (
            <p className="text-xs text-slate-400">Complete quizzes or log study sessions to detect weak subjects.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {data.weak_subjects.map((s) => (
                <span key={s} className="px-3 py-1 rounded-full text-xs bg-rose-500/20 text-rose-300 border border-rose-500/30">
                  {s}
                </span>
              ))}
            </div>
          )}

          <div className="pt-3 border-t border-slate-800 space-y-2.5">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-violet-400" />
              <h4 className="text-xs font-semibold text-slate-200">Personalized Recommendations</h4>
            </div>
            {data.recommendations.slice(0, 3).map((r) => (
              <div key={r.id} className="p-3 rounded-xl bg-[#090e22] border border-slate-800">
                <div className="text-xs font-semibold text-violet-300">{r.title}</div>
                <p className="text-[11px] text-slate-400 mt-1">{r.description}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="glass-card rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-3">Recent Study Activities</h3>
        {data.recent_activities.length === 0 ? (
          <p className="text-xs text-slate-400">No recorded sessions yet. Start chatting, uploading PDFs, or taking quizzes!</p>
        ) : (
          <div className="divide-y divide-slate-800/80">
            {data.recent_activities.map((a, i) => (
              <div key={i} className="py-2.5 flex items-center justify-between text-xs">
                <span className="text-slate-200 font-medium">{a.subject} <span className="text-slate-500">({a.type})</span></span>
                <span className="text-indigo-300">{a.minutes} min</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
