import React, { useEffect, useState } from 'react';
import { FileText, Send, Upload } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function PdfPage() {
  const { user } = useAuth();
  const [docs, setDocs] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const loadDocs = () => apiRequest('/rag/documents').then((d) => {
    setDocs(d);
    if (d.length > 0 && !selectedDoc) setSelectedDoc(d[0].id);
  }).catch(() => {});

  useEffect(() => {
    loadDocs();
  }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setBusy(true);
    try {
      const form = new FormData();
      form.append('file', file);
      const doc = await apiRequest('/rag/upload', { method: 'POST', body: form, isFormData: true });
      setSelectedDoc(doc.id);
      loadDocs();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const ask = async (e) => {
    e.preventDefault();
    if (!selectedDoc || !question.trim()) return;
    setError('');
    setBusy(true);
    try {
      const res = await apiRequest('/rag/ask', {
        method: 'POST',
        body: { document_id: selectedDoc, question: question.trim(), model_name: user?.preferred_model },
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <h3 className="text-sm font-semibold text-white">Local PDF Library (FAISS)</h3>
        <label className="flex flex-col items-center justify-center gap-2 p-6 rounded-2xl border-2 border-dashed border-indigo-500/40 hover:border-violet-400 cursor-pointer bg-[#080d20]">
          <Upload className="w-6 h-6 text-violet-400" />
          <span className="text-xs text-slate-300">{busy ? 'Indexing locally...' : 'Upload PDF (100% Local)'}</span>
          <input type="file" accept=".pdf" onChange={handleUpload} className="hidden" />
        </label>

        <div className="space-y-2">
          {docs.map((d) => (
            <button
              key={d.id}
              onClick={() => setSelectedDoc(d.id)}
              className={`w-full text-left p-3 rounded-xl border text-xs transition ${
                selectedDoc === d.id
                  ? 'bg-violet-600/25 border-violet-500/50 text-white'
                  : 'bg-[#090e22] border-slate-800 text-slate-400'
              }`}
            >
              <div className="flex items-center gap-2 font-medium">
                <FileText className="w-4 h-4 text-blue-400 shrink-0" />
                <span className="truncate">{d.filename}</span>
              </div>
              <div className="text-[11px] text-slate-500 mt-1">{d.chunk_count} FAISS chunks</div>
            </button>
          ))}
        </div>
      </div>

      <div className="lg:col-span-2 glass-card rounded-2xl p-6 flex flex-col justify-between space-y-4">
        <div>
          <h3 className="text-sm font-semibold text-white mb-2">Ask Questions About Your PDF</h3>
          {error && <div className="mb-3 p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-300">{error}</div>}
          {result && (
            <div className="space-y-3 mt-4">
              <div className="p-4 rounded-2xl bg-[#0a1026] border border-indigo-500/30 text-sm text-slate-200 whitespace-pre-wrap">
                {result.answer}
              </div>
              <div className="space-y-2">
                <p className="text-xs font-semibold text-slate-400">Retrieved Local Chunks:</p>
                {result.sources.map((s, i) => (
                  <div key={i} className="p-2.5 rounded-xl bg-black/30 border border-slate-800 text-[11px] text-slate-400">
                    {s}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <form onSubmit={ask} className="flex gap-2">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question grounded in your selected PDF..."
            className="flex-1 px-4 py-3 rounded-xl bg-[#090e22] border border-slate-700 text-sm focus:border-violet-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={busy || !selectedDoc}
            className="px-5 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 text-sm font-semibold flex items-center gap-2"
          >
            <Send className="w-4 h-4" /> Ask
          </button>
        </form>
      </div>
    </div>
  );
}
