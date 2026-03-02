import React, { useEffect, useRef, useState } from "react";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function useSpeechRecognition() {
  const [supported, setSupported] = useState(true);
  const [isRecording, setIsRecording] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState(null);
  const recognitionRef = useRef(null);

  useEffect(() => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setSupported(false);
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = true;
    recognition.continuous = true;

    recognition.onresult = (event) => {
      let text = "";
      for (let i = 0; i < event.results.length; i += 1) {
        text += event.results[i][0].transcript + " ";
      }
      setTranscript(text.trim());
    };

    recognition.onerror = (event) => {
      setError(event.error || "Speech recognition error");
      setIsRecording(false);
    };

    recognition.onend = () => {
      setIsRecording(false);
    };

    recognitionRef.current = recognition;

    return () => {
      recognition.stop();
    };
  }, []);

  const start = () => {
    if (!recognitionRef.current) return;
    setError(null);
    try {
      recognitionRef.current.start();
      setIsRecording(true);
    } catch {
      // start may throw if already started; ignore
    }
  };

  const stop = () => {
    if (!recognitionRef.current) return;
    recognitionRef.current.stop();
  };

  return {
    supported,
    isRecording,
    transcript,
    error,
    start,
    stop,
  };
}

export default function App() {
  const {
    supported,
    isRecording,
    transcript,
    error: speechError,
    start,
    stop,
  } = useSpeechRecognition();
  const [summary, setSummary] = useState("");
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [summaryError, setSummaryError] = useState(null);
  const autoSummarizeOnStop = useRef(false);

  const toggleRecording = () => {
    if (!supported) return;
    if (isRecording) {
      stop();
    } else {
      start();
    }
  };

  const summarize = async () => {
    if (!transcript.trim()) return;
    setLoadingSummary(true);
    setSummaryError(null);

    try {
      const response = await fetch(`${API_BASE}/summarize`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ text: transcript }),
      });

      if (!response.ok) {
        throw new Error("Summarization failed");
      }

      const data = await response.json();
      setSummary(data.summary || "");
    } catch (err) {
      setSummaryError(err.message || "Something went wrong");
    } finally {
      setLoadingSummary(false);
    }
  };

  useEffect(() => {
    if (!isRecording && autoSummarizeOnStop.current && transcript) {
      summarize();
      autoSummarizeOnStop.current = false;
    }
  }, [isRecording, transcript]);

  const handleMicClick = () => {
    if (isRecording) {
      autoSummarizeOnStop.current = true;
    }
    toggleRecording();
  };

  const statusMessage = (() => {
    if (!supported) {
      return "Speech recognition is not supported in this browser. Try Chrome on desktop.";
    }
    if (speechError) {
      return `Speech error: ${speechError}`;
    }
    if (loadingSummary) {
      return "Summarizing with OpenAI…";
    }
    if (isRecording) {
      return "Listening… speak naturally. Click again to stop.";
    }
    if (transcript) {
      return "Recording stopped. You can refine by clicking Summarize again.";
    }
    return "Tap the mic to start a live transcription.";
  })();

  return (
    <div className="app-shell">
      <div className="header">
        <div>
          <div className="title">Voice Notes</div>
          <div className="subtitle">
            Direct transcription on the left, OpenAI summary on the right.
          </div>
        </div>
        <div className="pill-row">
          <span className="pill">Web Speech API</span>
          <span className="pill">OpenAI gpt-4.1-mini</span>
        </div>
      </div>

      <div className="panels">
        <div className="panel">
          <div className="panel-title">Direct Transcription</div>
          <div className="panel-content">
            {transcript ? (
              <span>{transcript}</span>
            ) : (
              <span className="panel-placeholder">
                Your words will appear here in real time while you speak.
              </span>
            )}
          </div>
        </div>

        <div className="panel">
          <div className="panel-title">Summary</div>
          <div className="panel-content">
            {summary ? (
              <span>{summary}</span>
            ) : (
              <span className="panel-placeholder">
                When you stop recording, a concise summary will appear here. You
                can also update it manually.
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="controls">
        <button
          className={
            "mic-button" + (isRecording || loadingSummary ? " recording" : "")
          }
          onClick={handleMicClick}
          disabled={!supported || loadingSummary}
          aria-label={isRecording ? "Stop recording" : "Start recording"}
        >
          <span role="img" aria-hidden="true">
            🎙️
          </span>
        </button>
        <div className="mic-label">
          {isRecording ? "Tap to stop" : "Tap to record"}
        </div>
        <div className="pill-row">
          <button
            className="button-secondary"
            onClick={summarize}
            disabled={!transcript || loadingSummary}
          >
            {loadingSummary ? "Summarizing…" : "Summarize again"}
          </button>
        </div>
        <div
          className={
            "status" + (speechError || summaryError ? " status-error" : "")
          }
        >
          {summaryError ? `Summary error: ${summaryError}` : statusMessage}
        </div>
      </div>
    </div>
  );
}

