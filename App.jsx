import { useState, useCallback, useRef } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const StatusIcon = ({ state }) => {
  if (state === "loading") return (
    <div className="spinner">
      <div className="spinner-ring"></div>
    </div>
  );
  if (state === "success") return <span className="icon-check">✓</span>;
  if (state === "error") return <span className="icon-error">✕</span>;
  return null;
};

export default function App() {
  const [file, setFile] = useState(null);
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [result, setResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef(null);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = e.dataTransfer.files[0];
    if (dropped) validateAndSetFile(dropped);
  }, []);

  const validateAndSetFile = (f) => {
    const ext = f.name.split(".").pop().toLowerCase();
    if (!["csv", "xlsx", "xls"].includes(ext)) {
      setErrorMsg("Invalid file type. Please upload a .csv or .xlsx file.");
      setStatus("error");
      return;
    }
    if (f.size > 10 * 1024 * 1024) {
      setErrorMsg("File too large. Maximum size is 10MB.");
      setStatus("error");
      return;
    }
    setFile(f);
    setStatus("idle");
    setErrorMsg("");
  };

  const handleSubmit = async () => {
    if (!file || !email) return;

    setStatus("loading");
    setResult(null);
    setErrorMsg("");

    const formData = new FormData();
    formData.append("file", file);
    formData.append("email", email);

    try {
      const res = await fetch(`${API_URL}/api/v1/analyze`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "Analysis failed");
      }

      setResult(data);
      setStatus("success");
    } catch (err) {
      setErrorMsg(err.message || "Something went wrong. Please try again.");
      setStatus("error");
    }
  };

  const reset = () => {
    setFile(null);
    setEmail("");
    setStatus("idle");
    setResult(null);
    setErrorMsg("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return (
    <div className="app">
      <div className="noise-overlay"></div>
      <div className="grid-bg"></div>

      <header className="header">
        <div className="logo-wrap">
          <div className="logo-mark">R</div>
          <div className="logo-text">
            <span className="logo-brand">Rabbitt AI</span>
            <span className="logo-sub">Sales Intelligence</span>
          </div>
        </div>
        <nav className="nav-links">
          <a href={`${API_URL}/docs`} target="_blank" rel="noreferrer" className="nav-link">
            <span className="nav-dot"></span>API Docs
          </a>
          <a href={`${API_URL}/health`} target="_blank" rel="noreferrer" className="nav-link">
            <span className="nav-dot green"></span>Status
          </a>
        </nav>
      </header>

      <main className="main">
        <div className="hero">
          <div className="hero-badge">
            <span className="pulse-dot"></span>
            AI-Powered · Q1 2026 Ready
          </div>
          <h1 className="hero-title">
            Sales Insight
            <span className="hero-accent"> Automator</span>
          </h1>
          <p className="hero-desc">
            Upload your sales data. Receive an executive-grade AI summary in your inbox — instantly.
          </p>
        </div>

        <div className="card">
          {status !== "success" ? (
            <>
              {/* Drop Zone */}
              <div
                className={`drop-zone ${dragOver ? "drag-active" : ""} ${file ? "has-file" : ""}`}
                onDrop={handleDrop}
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                onDragLeave={() => setDragOver(false)}
                onClick={() => fileInputRef.current?.click()}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".csv,.xlsx,.xls"
                  style={{ display: "none" }}
                  onChange={(e) => e.target.files[0] && validateAndSetFile(e.target.files[0])}
                />

                {file ? (
                  <div className="file-info">
                    <div className="file-icon">📄</div>
                    <div className="file-details">
                      <span className="file-name">{file.name}</span>
                      <span className="file-size">{(file.size / 1024).toFixed(1)} KB · Ready to analyze</span>
                    </div>
                    <button className="file-remove" onClick={(e) => { e.stopPropagation(); setFile(null); }}>×</button>
                  </div>
                ) : (
                  <div className="drop-content">
                    <div className="drop-icon">↑</div>
                    <p className="drop-title">Drop your sales file here</p>
                    <p className="drop-hint">CSV or XLSX · max 10MB · click to browse</p>
                  </div>
                )}
              </div>

              {/* Email Input */}
              <div className="field">
                <label className="field-label">Recipient Email</label>
                <div className="input-wrap">
                  <span className="input-icon">@</span>
                  <input
                    type="email"
                    className="input"
                    placeholder="executive@company.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    disabled={status === "loading"}
                  />
                </div>
              </div>

              {/* Error */}
              {status === "error" && (
                <div className="alert alert-error">
                  <span>⚠</span> {errorMsg}
                </div>
              )}

              {/* Submit */}
              <button
                className={`btn-primary ${status === "loading" ? "btn-loading" : ""}`}
                onClick={handleSubmit}
                disabled={!file || !email || status === "loading"}
              >
                {status === "loading" ? (
                  <>
                    <span className="btn-spinner"></span>
                    Generating Insight...
                  </>
                ) : (
                  "Generate & Send Report →"
                )}
              </button>

              {status === "loading" && (
                <div className="progress-steps">
                  <div className="step active">Parsing data</div>
                  <div className="step-arrow">→</div>
                  <div className="step active">AI analysis</div>
                  <div className="step-arrow">→</div>
                  <div className="step">Sending email</div>
                </div>
              )}
            </>
          ) : (
            /* Success State */
            <div className="success-state">
              <div className="success-icon">✓</div>
              <h2 className="success-title">Report Delivered!</h2>
              <p className="success-msg">
                Your executive summary has been sent to <strong>{result?.email_sent_to}</strong>
              </p>
              <div className="result-stats">
                <div className="stat">
                  <span className="stat-num">{result?.rows_processed}</span>
                  <span className="stat-label">Records Analyzed</span>
                </div>
                <div className="stat-divider"></div>
                <div className="stat">
                  <span className="stat-num">1</span>
                  <span className="stat-label">AI Report Generated</span>
                </div>
                <div className="stat-divider"></div>
                <div className="stat">
                  <span className="stat-num">✉</span>
                  <span className="stat-label">Email Sent</span>
                </div>
              </div>

              {result?.summary_preview && (
                <div className="preview">
                  <div className="preview-header">Preview</div>
                  <p className="preview-text">{result.summary_preview}</p>
                </div>
              )}

              <button className="btn-secondary" onClick={reset}>
                ← Analyze Another File
              </button>
            </div>
          )}
        </div>

        {/* Feature Cards */}
        <div className="features">
          {[
            { icon: "🔒", title: "Secured", desc: "Rate limited, validated, CORS protected" },
            { icon: "⚡", title: "Instant", desc: "AI analysis in seconds via Gemini/Groq" },
            { icon: "📧", title: "Delivered", desc: "Formatted executive report to your inbox" },
          ].map((f) => (
            <div className="feature-card" key={f.title}>
              <span className="feature-icon">{f.icon}</span>
              <span className="feature-title">{f.title}</span>
              <span className="feature-desc">{f.desc}</span>
            </div>
          ))}
        </div>
      </main>

      <footer className="footer">
        <span>Rabbitt AI © 2026</span>
        <span className="footer-sep">·</span>
        <a href={`${API_URL}/docs`} target="_blank" rel="noreferrer">Swagger API</a>
        <span className="footer-sep">·</span>
        <span>Sales Insight Automator v1.0</span>
      </footer>
    </div>
  );
}
