import {
  Brain,
  ArrowRight,
  FileSearch,
  MessageSquare,
  Shield,
  Upload,
  Bot,
  User,
  FileText,
  Database,
  Check,
  Sparkles,
  Zap,
  Globe,
} from "lucide-react";

interface Props {
  onLaunchApp: () => void;
}

export function LandingPage({ onLaunchApp }: Props) {
  return (
    <div className="min-h-screen bg-white text-slate-900 overflow-hidden">
      {/* Nav */}
      <nav className="relative z-20 max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center">
            <Brain size={16} className="text-white" />
          </div>
          <span className="text-base font-bold tracking-tight">DocuMind</span>
        </div>
        <div className="flex items-center gap-6">
          <a href="#features" className="hidden sm:block text-sm text-slate-500 hover:text-slate-900 transition-colors">Features</a>
          <a href="#how" className="hidden sm:block text-sm text-slate-500 hover:text-slate-900 transition-colors">How it works</a>
          <button
            onClick={onLaunchApp}
            className="px-4 py-2 rounded-lg bg-slate-900 text-white text-sm font-medium hover:bg-slate-800 transition-colors"
          >
            Launch App
          </button>
        </div>
      </nav>

      {/* Hero */}
      <section className="relative">
        {/* Soft gradient background */}
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute top-[-20%] left-[-10%] w-[600px] h-[600px] rounded-full bg-blue-100/80 blur-[100px]" />
          <div className="absolute top-[-10%] right-[-5%] w-[500px] h-[500px] rounded-full bg-indigo-100/60 blur-[100px]" />
          <div className="absolute top-[30%] left-[30%] w-[400px] h-[400px] rounded-full bg-violet-100/40 blur-[100px]" />
        </div>

        {/* Dot pattern */}
        <div
          className="absolute inset-0 opacity-[0.4]"
          style={{
            backgroundImage: "radial-gradient(circle, #e2e8f0 1px, transparent 1px)",
            backgroundSize: "24px 24px",
          }}
        />

        <div className="relative z-10 max-w-6xl mx-auto px-6 pt-20 sm:pt-28 pb-8">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-slate-200 bg-white/80 backdrop-blur-sm text-sm text-slate-600 mb-8 shadow-sm">
            <Sparkles size={13} className="text-blue-600" />
            Enterprise RAG Platform
          </div>

          {/* Headline */}
          <h1 className="text-5xl sm:text-6xl lg:text-7xl font-extrabold leading-[1.05] tracking-tight max-w-4xl">
            Your documents.
            <br />
            <span className="bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600 bg-clip-text text-transparent">
              Your answers.
            </span>
          </h1>

          <p className="mt-6 text-lg sm:text-xl text-slate-500 max-w-xl leading-relaxed">
            Upload any document. Ask anything. Get precise, cited answers
            grounded in your actual data — not hallucinations.
          </p>

          <div className="mt-10 flex flex-wrap items-center gap-4">
            <button
              onClick={onLaunchApp}
              className="group inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold hover:from-blue-500 hover:to-indigo-500 transition-all shadow-lg shadow-blue-600/25"
            >
              Get Started
              <ArrowRight size={16} className="group-hover:translate-x-0.5 transition-transform" />
            </button>
            <div className="flex items-center gap-3 text-sm text-slate-400">
              <span className="flex items-center gap-1.5"><Check size={13} className="text-emerald-500" /> Free</span>
              <span className="flex items-center gap-1.5"><Check size={13} className="text-emerald-500" /> Open source</span>
              <span className="flex items-center gap-1.5"><Check size={13} className="text-emerald-500" /> Self-hosted</span>
            </div>
          </div>

          {/* App preview */}
          <div className="mt-20 sm:mt-24" style={{ perspective: "1200px" }}>
            <div
              className="rounded-2xl border border-slate-200/80 bg-white shadow-2xl shadow-slate-900/[0.08] overflow-hidden"
              style={{ transform: "rotateX(2deg)" }}
            >
              {/* Title bar */}
              <div className="flex items-center gap-2 px-5 py-3 border-b border-slate-100 bg-slate-50/80">
                <div className="flex gap-1.5">
                  <div className="w-3 h-3 rounded-full bg-red-400/80" />
                  <div className="w-3 h-3 rounded-full bg-amber-400/80" />
                  <div className="w-3 h-3 rounded-full bg-green-400/80" />
                </div>
                <div className="flex-1 text-center">
                  <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md bg-white border border-slate-200 text-xs text-slate-500">
                    <Brain size={10} />
                    DocuMind
                  </div>
                </div>
              </div>

              {/* Mock chat content */}
              <div className="flex">
                {/* Sidebar mock */}
                <div className="hidden sm:block w-56 border-r border-slate-100 p-4 bg-slate-50/50 space-y-3">
                  <div className="flex items-center gap-2 text-xs text-slate-600 font-medium px-2 py-1.5 bg-white rounded-lg border border-slate-200">
                    <MessageSquare size={12} /> Chat
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-400 px-2 py-1.5">
                    <FileText size={12} /> Documents
                  </div>
                  <div className="mt-4 pt-4 border-t border-slate-100 space-y-1">
                    <div className="text-[10px] uppercase tracking-wider text-slate-300 px-2 mb-2">Recent</div>
                    <div className="px-2 py-1.5 rounded-md bg-blue-50 text-xs text-blue-700 font-medium truncate">Nike 10-K Analysis</div>
                    <div className="px-2 py-1.5 text-xs text-slate-400 truncate">Q4 Financial Review</div>
                  </div>
                </div>

                {/* Chat area */}
                <div className="flex-1 p-6 sm:p-8 space-y-5 bg-slate-50/30">
                  {/* User message */}
                  <div className="flex gap-3 justify-end">
                    <div className="bg-slate-900 text-white rounded-2xl rounded-br-md px-4 py-3 text-sm max-w-sm leading-relaxed">
                      What were Nike's total revenues in FY2025 and how did they change?
                    </div>
                    <div className="w-8 h-8 rounded-full bg-slate-900 flex items-center justify-center flex-shrink-0">
                      <User size={13} className="text-white" />
                    </div>
                  </div>

                  {/* Bot message */}
                  <div className="flex gap-3">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center flex-shrink-0">
                      <Bot size={13} className="text-white" />
                    </div>
                    <div className="space-y-2.5 max-w-lg">
                      <div className="bg-white border border-slate-200 rounded-2xl rounded-bl-md px-4 py-3 text-sm text-slate-700 leading-relaxed shadow-sm">
                        Based on the 10-K filing, Nike's total revenues for FY2025 were <strong className="text-slate-900">$46.4 billion</strong>, representing a <strong className="text-slate-900">decline of approximately 7%</strong> compared to FY2024 revenues of $51.4 billion. The decrease was primarily driven by lower consumer demand in North America and EMEA.
                      </div>
                      <div className="flex items-center gap-4 px-1">
                        <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
                          <FileText size={10} />
                          Nike-Inc-2025_10K.pdf — p.42
                        </div>
                        <div className="flex items-center gap-1.5 text-[11px] text-emerald-600 font-medium">
                          <div className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                          93% match
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Input mock */}
                  <div className="mt-4 flex items-center gap-2 p-1.5 rounded-xl border border-slate-200 bg-white shadow-sm">
                    <div className="flex-1 px-3 py-2 text-sm text-slate-300">
                      Ask about your documents...
                    </div>
                    <div className="w-8 h-8 rounded-lg bg-slate-900 flex items-center justify-center">
                      <ArrowRight size={14} className="text-white" />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Tech strip */}
      <section className="relative z-10 max-w-6xl mx-auto px-6 py-16">
        <p className="text-center text-xs uppercase tracking-widest text-slate-300 mb-6">Powered by</p>
        <div className="flex flex-wrap items-center justify-center gap-8 sm:gap-12 text-sm font-semibold text-slate-300">
          {["OpenAI", "Milvus", "FastAPI", "React", "TypeScript", "Vite"].map((t) => (
            <span key={t}>{t}</span>
          ))}
        </div>
      </section>

      {/* Features */}
      <section id="features" className="relative z-10 max-w-6xl mx-auto px-6 py-20 sm:py-28">
        <div className="text-center mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 text-blue-700 text-xs font-semibold mb-4">
            <Zap size={12} /> Features
          </div>
          <h2 className="text-3xl sm:text-4xl font-bold tracking-tight">
            Everything you need to query your docs
          </h2>
          <p className="mt-3 text-slate-500 max-w-lg mx-auto">
            A complete RAG pipeline from ingestion to cited answers, built for accuracy and speed.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[
            { icon: Upload, title: "Multi-format ingestion", desc: "PDF, TXT, Markdown. Automatic parsing, chunking, and embedding with zero configuration.", color: "blue" },
            { icon: MessageSquare, title: "Conversational Q&A", desc: "Natural language queries with context-aware responses grounded in your uploaded documents.", color: "indigo" },
            { icon: FileSearch, title: "Source citations", desc: "Every answer links to specific pages with relevance scores. Click to preview the source PDF inline.", color: "violet" },
            { icon: Database, title: "Vector search", desc: "1536-dim embeddings in Milvus for sub-second cosine similarity retrieval across your entire corpus.", color: "blue" },
            { icon: Shield, title: "Document scoping", desc: "Filter queries to specific documents or search across everything. Precision when you need it.", color: "indigo" },
            { icon: Sparkles, title: "Smart suggestions", desc: "AI-generated question prompts based on your documents. Discover insights you didn't know to ask.", color: "violet" },
          ].map((f) => {
            const colorMap: Record<string, string> = {
              blue: "bg-blue-50 text-blue-600",
              indigo: "bg-indigo-50 text-indigo-600",
              violet: "bg-violet-50 text-violet-600",
            };
            return (
              <div
                key={f.title}
                className="group p-6 rounded-2xl border border-slate-200 bg-white hover:border-slate-300 hover:shadow-lg hover:shadow-slate-900/[0.04] transition-all"
              >
                <div className={`w-10 h-10 rounded-xl ${colorMap[f.color]} flex items-center justify-center mb-4`}>
                  <f.icon size={20} />
                </div>
                <h3 className="font-semibold mb-2">{f.title}</h3>
                <p className="text-sm text-slate-500 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="relative z-10 bg-slate-50 border-y border-slate-100">
        <div className="max-w-6xl mx-auto px-6 py-20 sm:py-28">
          <div className="text-center mb-16">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-semibold mb-4">
              <Globe size={12} /> How it works
            </div>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight">
              Three steps. That's it.
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-8 sm:gap-6">
            {[
              { n: "01", title: "Upload", desc: "Drop in your documents. Each file is parsed, split into semantic chunks, and embedded using OpenAI.", icon: Upload, color: "blue" },
              { n: "02", title: "Index", desc: "Chunks become vectors in Milvus — a purpose-built database for billion-scale similarity search.", icon: Database, color: "indigo" },
              { n: "03", title: "Ask", desc: "Query in plain English. Top-k chunks are retrieved and fed to GPT-4o-mini for cited answers.", icon: MessageSquare, color: "violet" },
            ].map((s) => {
              const colorMap: Record<string, string> = {
                blue: "from-blue-600 to-blue-500",
                indigo: "from-indigo-600 to-indigo-500",
                violet: "from-violet-600 to-violet-500",
              };
              return (
                <div key={s.n} className="relative p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
                  <div className="flex items-center gap-3 mb-5">
                    <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${colorMap[s.color]} flex items-center justify-center`}>
                      <s.icon size={18} className="text-white" />
                    </div>
                    <span className="text-3xl font-black text-slate-100">{s.n}</span>
                  </div>
                  <h3 className="text-lg font-semibold mb-2">{s.title}</h3>
                  <p className="text-sm text-slate-500 leading-relaxed">{s.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Stats */}
      <section className="relative z-10 max-w-6xl mx-auto px-6 py-20">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-6">
          {[
            { val: "1536", label: "Embedding dimensions" },
            { val: "<2s", label: "Avg response time" },
            { val: "500", label: "Tokens per chunk" },
            { val: "Top-5", label: "Retrieval depth" },
          ].map((s) => (
            <div key={s.label} className="text-center p-6 rounded-2xl bg-slate-50 border border-slate-100">
              <div className="text-2xl sm:text-3xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">{s.val}</div>
              <div className="text-xs text-slate-400 mt-1.5 font-medium">{s.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="relative z-10 max-w-6xl mx-auto px-6 py-24 sm:py-28 text-center">
        <div className="relative p-12 sm:p-16 rounded-3xl bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 overflow-hidden">
          {/* Subtle glow */}
          <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[400px] h-[200px] bg-blue-500/20 blur-[100px] rounded-full" />
          <div className="relative">
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white mb-4">
              Stop searching. Start asking.
            </h2>
            <p className="text-slate-400 max-w-md mx-auto mb-8">
              Get cited, verifiable answers from your knowledge base in seconds.
            </p>
            <button
              onClick={onLaunchApp}
              className="group inline-flex items-center gap-2 px-8 py-4 rounded-xl bg-white text-slate-900 font-semibold text-base hover:bg-slate-100 transition-all shadow-lg"
            >
              Launch DocuMind
              <ArrowRight size={18} className="group-hover:translate-x-0.5 transition-transform" />
            </button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-slate-100">
        <div className="max-w-6xl mx-auto px-6 py-6 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-5 h-5 rounded bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center">
              <Brain size={10} className="text-white" />
            </div>
            <span className="text-xs font-semibold text-slate-500">DocuMind</span>
          </div>
          <span className="text-xs text-slate-400">Open source RAG platform</span>
        </div>
      </footer>
    </div>
  );
}
