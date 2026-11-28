import React, { useEffect, useState } from 'react';
import { CheckCircle, Sparkles, XCircle } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function QuizPage() {
  const { user } = useAuth();
  const [topic, setTopic] = useState('Python Data Structures');
  const [subject, setSubject] = useState('Computer Science');
  const [difficulty, setDifficulty] = useState('medium');
  const [numQ, setNumQ] = useState(5);
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState([]);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const loadHistory = () => apiRequest('/quiz/list').then(setHistory).catch(() => {});
  useEffect(() => { loadHistory(); }, []);

  const generate = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setBusy(true);
    try {
      const q = await apiRequest('/quiz/generate', {
        method: 'POST',
        body: { topic, subject, difficulty, num_questions: Number(numQ), model_name: user?.preferred_model },
      });
      setQuiz(q);
      setAnswers(new Array(q.questions.length).fill(0));
      loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const submit = async () => {
    if (!quiz) return;
    setBusy(true);
    try {
      const res = await apiRequest(`/quiz/${quiz.id}/submit`, { method: 'POST', body: { answers } });
      setResult(res);
      loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={generate} className="glass-card rounded-2xl p-6 grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
        <div className="md:col-span-2">
          <label className="block text-xs text-slate-400 mb-1">Topic</label>
          <input value={topic} onChange={(e) => setTopic(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-[#090e22] border border-slate-700 text-sm" />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Subject</label>
          <input value={subject} onChange={(e) => setSubject(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-[#090e22] border border-slate-700 text-sm" />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Difficulty</label>
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-[#090e22] border border-slate-700 text-sm">
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>
        </div>
        <button type="submit" disabled={busy} className="py-2.5 px-4 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 text-sm font-semibold flex items-center justify-center gap-2">
          <Sparkles className="w-4 h-4" /> {busy ? 'Generating...' : 'Generate Quiz'}
        </button>
      </form>

      {error && <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-300">{error}</div>}

      {quiz && (
        <div className="glass-card rounded-2xl p-6 space-y-5">
          <h3 className="text-base font-bold text-white">{quiz.title}</h3>
          {quiz.questions.map((q, qi) => (
            <div key={q.id} className="p-4 rounded-xl bg-[#090e22] border border-slate-800 space-y-2">
              <p className="text-sm font-medium text-white">{qi + 1}. {q.prompt}</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {q.options.map((opt, oi) => (
                  <button
                    key={oi}
                    type="button"
                    onClick={() => setAnswers((prev) => prev.map((v, idx) => (idx === qi ? oi : v)))}
                    className={`text-left px-3 py-2 rounded-lg text-xs border transition ${
                      answers[qi] === oi ? 'bg-violet-600/30 border-violet-400 text-white' : 'border-slate-800 text-slate-300 hover:bg-white/5'
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </div>
          ))}
          <button onClick={submit} disabled={busy} className="px-6 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-sm font-semibold">
            Submit Answers
          </button>
        </div>
      )}

      {result && (
        <div className="glass-card rounded-2xl p-6 space-y-3">
          <div className="text-lg font-bold text-emerald-400">
            Score: {result.score_pct}% ({result.correct_count}/{result.total_questions})
          </div>
          {result.breakdown.map((b, i) => (
            <div key={i} className="p-3 rounded-xl bg-[#090e22] border border-slate-800 text-xs space-y-1">
              <div className="flex items-center gap-2 font-semibold text-white">
                {b.is_correct ? <CheckCircle className="w-4 h-4 text-emerald-400" /> : <XCircle className="w-4 h-4 text-rose-400" />}
                <span>{b.prompt}</span>
              </div>
              <p className="text-slate-400">{b.explanation}</p>
            </div>
          ))}
        </div>
      )}

      <div className="glass-card rounded-2xl p-6">
        <h3 className="text-sm font-semibold text-white mb-3">Quiz History</h3>
        <div className="divide-y divide-slate-800 text-xs">
          {history.map((h) => (
            <div key={h.id} className="py-2 flex justify-between">
              <span className="text-slate-200">{h.title} ({h.subject})</span>
              <span className="text-violet-300">{h.last_score !== null ? `${h.last_score}%` : 'Not attempted'}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
