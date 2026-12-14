"use client";

import { useEffect, useState } from "react";
import type { ChangeEvent } from "react";
import { apiRequest } from "@/lib/api";
import ChatInterface from "@/components/ChatInterface";

interface Document {
  document_id: string;
  filename: string;
  total_chunks: number;
  status: string;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: {
    document_id: string;
    page_number: number | null;
  }[];
}

interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  updatedAt: string;
  workspaceId?: string;
  workspaceToken?: string;
}

const STORAGE_KEY = "ragforu_conversations";
const INITIAL_VISIBLE_CONVERSATIONS = 20;

export default function WorkspaceLayout() {
  const [sessionStatus, setSessionStatus] = useState("Connecting...");
  const [documents, setDocuments] = useState<Document[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");
  const [isCreatingChat, setIsCreatingChat] = useState(false);
  const [deletingDocumentId, setDeletingDocumentId] = useState<string | null>(
    null
  );

  // Conversation history
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<
    string | null
  >(null);

  const [historyLoaded, setHistoryLoaded] = useState(false);

  const [visibleConversationCount, setVisibleConversationCount] = useState(
    INITIAL_VISIBLE_CONVERSATIONS
  );

  // Load conversation history from localStorage.
  useEffect(() => {
    try {
      const savedHistory = localStorage.getItem(STORAGE_KEY);

      if (savedHistory) {
        const parsedHistory = JSON.parse(savedHistory);

        if (Array.isArray(parsedHistory.conversations)) {
          const savedConversations: Conversation[] =
            parsedHistory.conversations;

          setConversations(savedConversations);

          const savedActiveId = parsedHistory.activeConversationId;

          const activeExists = savedConversations.some(
            (conversation) => conversation.id === savedActiveId
          );

          setActiveConversationId(
            activeExists ? savedActiveId : savedConversations[0]?.id || null
          );
        }
      }
    } catch {
      console.error("Unable to load conversation history.");
    } finally {
      setHistoryLoaded(true);
    }
  }, []);

  // Save conversation history whenever it changes.
  useEffect(() => {
    if (!historyLoaded) {
      return;
    }

    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          conversations,
          activeConversationId,
        })
      );
    } catch {
      console.error("Unable to save conversation history.");
    }
  }, [conversations, activeConversationId, historyLoaded]);

  // Create a new backend workspace.
  async function createWorkspace() {
    const result = await apiRequest("/session", {
      method: "POST",
    });

    if (!result.workspace_id || !result.workspace_token) {
      throw new Error("Unable to create a private workspace.");
    }

    return {
      workspaceId: result.workspace_id,
      workspaceToken: result.workspace_token,
    };
  }

  // Update a conversation with its workspace details.
  function saveConversationWorkspace(
    conversationId: string,
    workspaceId: string,
    workspaceToken: string
  ) {
    setConversations((previous) =>
      previous.map((conversation) =>
        conversation.id === conversationId
          ? {
              ...conversation,
              workspaceId,
              workspaceToken,
            }
          : conversation
      )
    );
  }

  // Initialize existing conversations and restore the legacy workspace.
  useEffect(() => {
    if (!historyLoaded) {
      return;
    }

    async function initializeWorkspace() {
      // First-time visitor: create the first conversation and workspace.
      if (conversations.length === 0) {
        try {
          const workspace = await createWorkspace();

          const newConversation: Conversation = {
            id: crypto.randomUUID(),
            title: "New Chat",
            messages: [],
            updatedAt: new Date().toISOString(),
            workspaceId: workspace.workspaceId,
            workspaceToken: workspace.workspaceToken,
          };

          setConversations([newConversation]);
          setActiveConversationId(newConversation.id);
          setDocuments([]);
          setSessionStatus("Private Workspace");
        } catch {
          setSessionStatus("Connection failed");
        }

        return;
      }

      // Restore the previously active conversation.
      const activeConversation =
        conversations.find(
          (conversation) => conversation.id === activeConversationId
        ) || conversations[0];

      if (!activeConversation) {
        return;
      }

      if (activeConversation.workspaceToken) {
        setSessionStatus("Private Workspace");
        await fetchDocuments(activeConversation.workspaceToken);
        return;
      }

      // Try to migrate the previous shared workspace.
      try {
        const result = await apiRequest("/session/migrate", {
          method: "POST",
        });

        if (result.workspace_id && result.workspace_token) {
          saveConversationWorkspace(
            activeConversation.id,
            result.workspace_id,
            result.workspace_token
          );

          setSessionStatus("Private Workspace");
          await fetchDocuments(result.workspace_token);
        } else {
          setSessionStatus("Previous workspace unavailable");
        }
      } catch {
        setSessionStatus("Previous workspace unavailable");
        setDocuments([]);
      }
    }

    initializeWorkspace();

    // Run initialization only after local conversation history is loaded.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [historyLoaded]);

  // Retrieve documents belonging to a specific workspace.
  async function fetchDocuments(workspaceToken: string) {
    try {
      const result = await apiRequest("/documents", {}, workspaceToken);

      setDocuments(result.documents || []);
    } catch {
      console.error("Unable to retrieve documents.");
      setDocuments([]);
    }
  }

  // Ensure that a conversation has its own workspace.
  async function ensureConversationWorkspace(conversation: Conversation) {
    if (conversation.workspaceToken) {
      return conversation.workspaceToken;
    }

    const workspace = await createWorkspace();

    saveConversationWorkspace(
      conversation.id,
      workspace.workspaceId,
      workspace.workspaceToken
    );

    return workspace.workspaceToken;
  }

  // Create a new conversation with a completely new workspace.
  async function handleNewChat() {
    if (isCreatingChat) {
      return;
    }

    setIsCreatingChat(true);
    setUploadStatus("");
    setDocuments([]);

    try {
      const workspace = await createWorkspace();

      const newConversation: Conversation = {
        id: crypto.randomUUID(),
        title: "New Chat",
        messages: [],
        updatedAt: new Date().toISOString(),
        workspaceId: workspace.workspaceId,
        workspaceToken: workspace.workspaceToken,
      };

      setConversations((previous) => [newConversation, ...previous]);

      setActiveConversationId(newConversation.id);
      setSessionStatus("Private Workspace");
    } catch {
      setSessionStatus("Connection failed");
      setUploadStatus("Unable to create a new workspace.");
    } finally {
      setIsCreatingChat(false);
    }
  }

  // Select an existing conversation.
  async function handleSelectConversation(conversationId: string) {
    if (conversationId === activeConversationId) {
      return;
    }

    setActiveConversationId(conversationId);
    setDocuments([]);
    setUploadStatus("");

    const selectedConversation = conversations.find(
      (conversation) => conversation.id === conversationId
    );

    if (!selectedConversation) {
      return;
    }

    setSessionStatus("Connecting...");

    try {
      const workspaceToken = await ensureConversationWorkspace(
        selectedConversation
      );

      setSessionStatus("Private Workspace");
      await fetchDocuments(workspaceToken);
    } catch {
      setSessionStatus("Connection failed");
    }
  }

  // Delete an individual uploaded document.
  async function handleDeleteDocument(document: Document) {
    const confirmed = window.confirm(
      `Are you sure you want to permanently delete "${document.filename}"?`
    );

    if (!confirmed) {
      return;
    }

    const activeConversation = conversations.find(
      (conversation) => conversation.id === activeConversationId
    );

    if (!activeConversation?.workspaceToken) {
      setUploadStatus("Unable to identify the current workspace.");
      return;
    }

    setDeletingDocumentId(document.document_id);
    setUploadStatus("");

    try {
      await apiRequest(
        `/documents/${document.document_id}`,
        {
          method: "DELETE",
        },
        activeConversation.workspaceToken
      );

      setDocuments((previous) =>
        previous.filter(
          (item) => item.document_id !== document.document_id
        )
      );

      setUploadStatus(`"${document.filename}" was deleted successfully.`);
    } catch (error) {
      setUploadStatus(
        error instanceof Error
          ? error.message
          : "Unable to delete the document. Please try again."
      );
    } finally {
      setDeletingDocumentId(null);
    }
  }

  // Delete an individual conversation from browser history.
  // Its backend workspace is intentionally not deleted.
  function handleDeleteConversation(conversationId: string) {
    const remainingConversations = conversations.filter(
      (conversation) => conversation.id !== conversationId
    );

    setConversations(remainingConversations);

    if (activeConversationId === conversationId) {
      setActiveConversationId(null);
      setDocuments([]);

      if (remainingConversations.length === 0) {
        setSessionStatus("No active workspace");
      }
    }
  }

  // Update messages and automatically save the conversation.
  function handleMessagesChange(updatedMessages: Message[]) {
    if (!activeConversationId) {
      return;
    }

    const firstUserMessage = updatedMessages.find(
      (message) => message.role === "user"
    );

    const conversationTitle = firstUserMessage
      ? firstUserMessage.content.slice(0, 35) +
        (firstUserMessage.content.length > 35 ? "..." : "")
      : "New Chat";

    const updatedAt = new Date().toISOString();

    setConversations((previous) =>
      previous
        .map((conversation) =>
          conversation.id === activeConversationId
            ? {
                ...conversation,
                title:
                  conversation.title === "New Chat"
                    ? conversationTitle
                    : conversation.title,
                messages: updatedMessages,
                updatedAt,
              }
            : conversation
        )
        .sort(
          (a, b) =>
            new Date(b.updatedAt).getTime() -
            new Date(a.updatedAt).getTime()
        )
    );
  }

  // Validate and upload selected documents.
  async function handleFileUpload(event: ChangeEvent<HTMLInputElement>) {
    const selectedFiles = Array.from(event.target.files || []);

    if (selectedFiles.length === 0) {
      return;
    }

    const activeConversation = conversations.find(
      (conversation) => conversation.id === activeConversationId
    );

    if (!activeConversation) {
      setUploadStatus("Please create or select a conversation first.");
      event.target.value = "";
      return;
    }

    // Maximum 5 files.
    if (selectedFiles.length > 5) {
      setUploadStatus("You can upload a maximum of 5 files at a time.");
      event.target.value = "";
      return;
    }

    // Check file extensions.
    const allowedExtensions = [".pdf", ".docx", ".txt"];

    for (const file of selectedFiles) {
      const extension = file.name
        .substring(file.name.lastIndexOf("."))
        .toLowerCase();

      if (!allowedExtensions.includes(extension)) {
        setUploadStatus("Only PDF, DOCX and TXT files are supported.");
        event.target.value = "";
        return;
      }

      // Maximum 10 MB per file.
      if (file.size > 10 * 1024 * 1024) {
        setUploadStatus(
          `${file.name} exceeds the 10 MB file size limit.`
        );
        event.target.value = "";
        return;
      }
    }

    // Maximum 50 MB combined.
    const totalSize = selectedFiles.reduce(
      (total, file) => total + file.size,
      0
    );

    if (totalSize > 50 * 1024 * 1024) {
      setUploadStatus("The combined upload size cannot exceed 50 MB.");
      event.target.value = "";
      return;
    }

    const formData = new FormData();

    selectedFiles.forEach((file) => {
      formData.append("files", file);
    });

    setIsUploading(true);
    setUploadStatus("Uploading and processing documents...");

    try {
      const workspaceToken = await ensureConversationWorkspace(
        activeConversation
      );

      const result = await apiRequest(
        "/upload",
        {
          method: "POST",
          body: formData,
        },
        workspaceToken
      );

      setUploadStatus(result.message);

      await fetchDocuments(workspaceToken);
    } catch (error) {
      setUploadStatus(
        error instanceof Error
          ? error.message
          : "Unable to upload documents. Please try again."
      );
    } finally {
      setIsUploading(false);
      event.target.value = "";
    }
  }

  const activeConversation = conversations.find(
    (conversation) => conversation.id === activeConversationId
  );

  const sortedConversations = [...conversations].sort(
    (a, b) =>
      new Date(b.updatedAt).getTime() -
      new Date(a.updatedAt).getTime()
  );

  const visibleConversations = sortedConversations.slice(
    0,
    visibleConversationCount
  );

  return (
    <main
      className="relative flex min-h-screen overflow-hidden bg-[#080b12] text-white"
      style={{
        backgroundImage: `
          radial-gradient(
            ellipse at 0% 0%,
            rgba(32, 201, 195, 0.38),
            transparent 45%
          ),
          radial-gradient(
            ellipse at 100% 0%,
            rgba(167, 139, 250, 0.38),
            transparent 45%
          ),
          radial-gradient(
            ellipse at 0% 100%,
            rgba(167, 139, 250, 0.32),
            transparent 45%
          ),
          radial-gradient(
            ellipse at 100% 100%,
            rgba(32, 201, 195, 0.38),
            transparent 45%
          )
        `,
      }}
    >
      {/* Left Sidebar */}
      <aside className="flex w-72 flex-col border-r border-white/10 bg-[#0c101a]/90 p-6">
        <h1 className="text-2xl font-bold">
          <span className="text-white">RAG</span>
          <span className="bg-gradient-to-r from-teal-400 to-purple-400 bg-clip-text text-transparent">
            forU
          </span>
        </h1>

        <p className="mt-2 text-xs text-gray-500">
          Your personal document AI assistant
        </p>

        {/* New Chat Button */}
        <button
          onClick={handleNewChat}
          disabled={isCreatingChat}
          className="mt-10 w-full rounded-xl border border-teal-400/30 bg-teal-400/10 px-4 py-3 text-sm text-teal-300 hover:bg-teal-400/20 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isCreatingChat ? "Creating Chat..." : "+ New Chat"}
        </button>

        {/* Recent Conversations */}
        <div className="mt-10 flex-1 overflow-y-auto">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            Recent Conversations
          </h2>

          {visibleConversations.length === 0 ? (
            <p className="mt-5 text-sm text-gray-600">
              No conversations yet
            </p>
          ) : (
            <div className="mt-4 space-y-2">
              {visibleConversations.map((conversation) => (
                <div
                  key={conversation.id}
                  className={`group flex items-center gap-2 rounded-lg px-3 py-2 ${
                    activeConversationId === conversation.id
                      ? "bg-teal-400/10"
                      : "hover:bg-white/5"
                  }`}
                >
                  <button
                    onClick={() =>
                      handleSelectConversation(conversation.id)
                    }
                    className="min-w-0 flex-1 truncate text-left text-sm text-gray-300"
                    title={conversation.title}
                  >
                    {conversation.title}
                  </button>

                  <button
                    onClick={() =>
                      handleDeleteConversation(conversation.id)
                    }
                    aria-label="Delete conversation"
                    title="Delete conversation"
                    className="shrink-0 text-gray-600 opacity-0 hover:text-red-400 group-hover:opacity-100"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Load More Button */}
          {visibleConversationCount < sortedConversations.length && (
            <button
              onClick={() =>
                setVisibleConversationCount((previous) => previous + 20)
              }
              className="mt-4 text-xs text-teal-400 hover:text-teal-300"
            >
              Load More
            </button>
          )}
        </div>

        <div className="mt-6 border-t border-white/10 pt-5">
          <p className="text-xs text-gray-500">
            RAGforU · Document-grounded AI
          </p>

          <p className="mt-2 text-xs text-gray-600">
            Conversations are saved in this browser only.
          </p>
        </div>
      </aside>

      {/* Main Workspace */}
      <section className="flex flex-1 flex-col">
        {/* Header */}
        <header className="flex items-center justify-between border-b border-white/10 px-8 py-5">
          <div>
            <h2 className="text-lg font-semibold">
              Your Workspace
            </h2>

            <p className="mt-1 text-xs text-gray-500">
              Upload documents and explore their content.
            </p>
          </div>

          {/* Session Status */}
          <span
            className={`rounded-full border px-3 py-1 text-xs ${
              sessionStatus === "Private Workspace"
                ? "border-teal-400/20 bg-teal-400/10 text-teal-300"
                : "border-yellow-400/20 bg-yellow-400/10 text-yellow-300"
            }`}
          >
            ● {sessionStatus}
          </span>
        </header>

        {/* Main Content */}
        <div className="flex flex-1 items-center justify-center overflow-y-auto p-8">
          <div className="w-full max-w-3xl">
            {/* Welcome Section */}
            <div className="text-center">
              <h1 className="text-3xl font-semibold">
                Welcome to RAGforU
              </h1>

              <p className="mt-3 text-gray-400">
                Your documents hold the answers. Let's explore them together.
              </p>
            </div>

            {/* Document Upload Section */}
            <div className="mt-12 rounded-2xl border border-dashed border-teal-400/30 bg-gradient-to-br from-teal-400/5 to-purple-400/5 p-12 text-center">
              <div className="text-4xl">📄</div>

              <h3 className="mt-5 text-lg font-medium">
                Upload your documents
              </h3>

              <p className="mt-2 text-sm text-gray-500">
                PDF, DOCX and TXT files are supported.
              </p>

              {/* Hidden File Input */}
              <input
                id="document-upload"
                type="file"
                accept=".pdf,.docx,.txt"
                multiple
                onChange={handleFileUpload}
                disabled={
                  isUploading ||
                  isCreatingChat ||
                  sessionStatus !== "Private Workspace" ||
                  !activeConversation
                }
                className="hidden"
              />

              {/* Choose Documents Button */}
              <label
                htmlFor="document-upload"
                className={`mt-6 inline-block rounded-xl bg-gradient-to-r from-teal-500 to-purple-500 px-6 py-3 text-sm font-semibold text-white ${
                  isUploading ||
                  isCreatingChat ||
                  sessionStatus !== "Private Workspace" ||
                  !activeConversation
                    ? "cursor-not-allowed opacity-50"
                    : "cursor-pointer hover:opacity-90"
                }`}
              >
                {isUploading ? "Processing..." : "Choose Documents"}
              </label>

              <p className="mt-4 text-xs text-gray-600">
                Maximum 5 files · 10 MB per file · 50 MB combined
              </p>

              {/* Upload Status */}
              {uploadStatus && (
                <p className="mt-5 text-sm text-teal-300">
                  {uploadStatus}
                </p>
              )}
            </div>

            {/* Uploaded Documents Section */}
            <div className="mt-8 rounded-2xl border border-white/10 bg-white/[0.02] p-6">
              <h3 className="font-medium">
                Uploaded Documents
              </h3>

              {documents.length === 0 ? (
                <p className="mt-4 text-sm text-gray-500">
                  No documents uploaded yet.
                </p>
              ) : (
                <div className="mt-5 space-y-3">
                  {documents.map((document) => (
                    <div
                      key={document.document_id}
                      className="flex items-center justify-between rounded-xl border border-white/10 bg-white/[0.03] p-4"
                    >
                      <div>
                        <p className="text-sm font-medium text-white">
                          📄 {document.filename}
                        </p>

                        <p className="mt-1 text-xs text-gray-500">
                          {document.total_chunks} text chunks
                        </p>
                      </div>

                      <div className="flex items-center gap-4">
                        <span className="text-xs text-teal-300">
                          {document.status}
                        </span>

                        <button
                          onClick={() => handleDeleteDocument(document)}
                          disabled={
                            deletingDocumentId !== null ||
                            isUploading
                          }
                          title="Delete document"
                          aria-label={`Delete ${document.filename}`}
                          className="rounded-lg border border-red-400/20 bg-red-400/10 px-3 py-1.5 text-xs text-red-300 transition hover:bg-red-400/20 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          {deletingDocumentId === document.document_id
                            ? "Deleting..."
                            : "Delete"}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Chat Interface */}
            <ChatInterface
              messages={activeConversation?.messages || []}
              onMessagesChange={handleMessagesChange}
              workspaceToken={activeConversation?.workspaceToken || null}
            />
          </div>
        </div>
      </section>
    </main>
  );
}