"use client";

import { useState, useRef, useEffect } from "react";
import type { KeyboardEvent } from "react";
import { apiRequest } from "@/lib/api";

interface Source {
  document_id: string;
  page_number: number | null;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
}

interface ChatInterfaceProps {
  messages: Message[];
  onMessagesChange: (messages: Message[]) => void;
  workspaceToken: string | null;
}

export default function ChatInterface({
  messages,
  onMessagesChange,
  workspaceToken,
}: ChatInterfaceProps) {
  const [question, setQuestion] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Automatically scroll to the latest message.
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, isLoading]);

  // Send the user's question to the backend.
  async function handleSendMessage() {
    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || isLoading) {
      return;
    }

    if (!workspaceToken) {
      setError("Workspace is not ready. Please try again.");
      return;
    }

    const userMessage: Message = {
      role: "user",
      content: trimmedQuestion,
    };

    const updatedMessages = [
      ...messages,
      userMessage,
    ];

    // Immediately update the conversation.
    onMessagesChange(updatedMessages);

    setQuestion("");
    setError("");
    setIsLoading(true);

    try {
      const response = await apiRequest(
        "/chat",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            question: trimmedQuestion,
          }),
        },
        workspaceToken
      );

      const assistantMessage: Message = {
        role: "assistant",
        content: response.answer,
        sources: response.sources || [],
      };

      // Save the user's question and the assistant's answer.
      onMessagesChange([
        ...updatedMessages,
        assistantMessage,
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to send your question. Please try again."
      );
    } finally {
      setIsLoading(false);
    }
  }

  // Allow users to send questions using Enter.
  function handleKeyDown(
    event: KeyboardEvent<HTMLInputElement>
  ) {
    if (event.key === "Enter") {
      event.preventDefault();
      handleSendMessage();
    }
  }

  return (
    <div className="mt-8 rounded-2xl border border-white/10 bg-white/[0.02] p-6">

      <h3 className="font-medium">
        Ask questions about your documents
      </h3>

      <p className="mt-2 text-sm text-gray-500">
        Your answers will be based on the content of your uploaded documents.
      </p>

      {/* Conversation Area */}
      <div className="mt-6 min-h-40 max-h-[500px] overflow-y-auto rounded-xl border border-white/10 bg-black/20 p-4">

        {messages.length === 0 && (
          <p className="py-12 text-center text-sm text-gray-500">
            Your conversation will appear here.
          </p>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`mb-5 flex ${
              message.role === "user"
                ? "justify-end"
                : "justify-start"
            }`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                message.role === "user"
                  ? "bg-teal-500/20 text-teal-100"
                  : "border border-white/10 bg-white/5 text-gray-200"
              }`}
            >
              <p className="whitespace-pre-wrap">
                {message.content}
              </p>

              {/* Display source information */}
              {message.role === "assistant" &&
                message.sources &&
                message.sources.length > 0 && (
                  <div className="mt-4 border-t border-white/10 pt-3">
                    <p className="mb-2 text-xs font-semibold text-teal-400">
                      Sources
                    </p>

                    {message.sources.map((source, sourceIndex) => (
                      <p
                        key={sourceIndex}
                        className="text-xs text-gray-400"
                      >
                        Document: {source.document_id}
                        {source.page_number !== null &&
                          ` | Page: ${source.page_number}`}
                      </p>
                    ))}
                  </div>
                )}
            </div>
          </div>
        ))}

        {/* Loading Indicator */}
        {isLoading && (
          <p className="text-sm text-teal-400">
            RAGforU is thinking...
          </p>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Error Message */}
      {error && (
        <p className="mt-3 text-sm text-red-400">
          {error}
        </p>
      )}

      {/* Question Input */}
      <div className="mt-5 flex gap-3">

        <input
          type="text"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask something about your documents..."
          maxLength={2000}
          disabled={isLoading}
          className="flex-1 rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none placeholder:text-gray-600 focus:border-teal-400/50 disabled:opacity-50"
        />

        <button
          onClick={handleSendMessage}
          disabled={!question.trim() || isLoading}
          className="rounded-xl bg-gradient-to-r from-teal-500 to-purple-500 px-6 py-3 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {isLoading ? "Sending..." : "Send"}
        </button>

      </div>
    </div>
  );
}