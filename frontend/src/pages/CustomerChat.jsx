import React, { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import KPICards from "../components/KPICards"

// Customer Chat Page
const CustomerChat = () => {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState("")
  const [conversationId, setConversationId] = useState("")
  const [awb, setAwb] = useState("")
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  // Load conversation or start new one
  useEffect(() => {
    // Try to load existing conversation or start new
    const storedId = localStorage.getItem("rescueai_conversation_id")
    if (storedId) {
      setConversationId(storedId)
    } else {
      startNewConversation()
    }
  }, [])

  const startNewConversation = async () => {
    setLoading(true)
    try {
      const res = await fetch("/api/conversations/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          awb: "AWB" + Date.now(),
          tms_api_key: "test_key_123",
        }),
      })
      const data = await res.json()
      setConversationId(data.conversation_id)
      setAwb(data.awb)
      setMessages(data.messages || [])
      localStorage.setItem("rescueai_conversation_id", data.conversation_id)
    } catch (err) {
      console.error("Failed to start conversation:", err)
    } finally {
      setLoading(false)
    }
  }

  const sendMessage = async () => {
    if (!input.trim() || !conversationId) return

    setLoading(true)
    setMessages((prev) => [...prev, { role: "customer", text: input }])
    setInput("")

    try {
      const res = await fetch("/api/conversations/" + conversationId + "/message", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: input }),
      })
      const data = await res.json()

      // Add agent replies
      if (data.messages && data.messages.length > 0) {
        // Filter out the customer message we just added, keep only agent replies
        const lastCustomerIndex = setMessages.length - 1
        setMessages((prev) => {
          // Remove the customer message we just added
          const filtered = prev.slice(0, lastCustomerIndex)
          // Add all messages from the response (agent replies)
          const agentMessages = data.messages
            .filter((m) => m.role === "agent")
            .map((m) => ({ role: "agent", text: m.text }))
          return [...filtered, ...agentMessages]
        })
      }
    } catch (err) {
      console.error("Failed to send message:", err)
      // Add error message
      setMessages((prev) => [
        ...prev,
        {
          role: "agent",
          text: "Sorry, I'm having trouble processing your message. Please try again.",
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  // Handle Enter key
  const handleKeyDown = (e) => {
    if (e.key === "Enter") {
      sendMessage()
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <nav>
        <div className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-6 py-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
                  <svg
                    className="w-6 h-6 text-white"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M13 16l-4-4 4-4m0 0l6 6-6 6M13 16l1-1zm.76-5.24a7 7 0 01-9.9 0A7.001 7.001 0 012 7.07m15.06 0c.76 0 1.5.14 2.23.43a7.001 7.001 0 01.88 1.41l.41.41a7.001 7.001 0 01-1.41 1.42l-.41-.41A7.07 7.07 0 0117 16.07m0 0H6m13.94 0c-.76 0-1.5-.14-2.23-.43a7.001 7.001 0 00-1.88-1.41l-.41-.41a7.001 7.001 0 011.41-1.42l.41.41A7.07 7.07 0 017 16.07m0 0h13.94m-2.81 7h2.81m0-7H5.07m0 7h2.81m2.81-7h2.81m0 7H15.74m0 7l-2.81 2.81m2.81-2.81l2.81-2.81M15.74 21h2.81m2.81-7h2.81M10.94 4.5a1 1 0 01-.86-.5h.86a1 1 0 01.86.5l-.85 1.87a1 1 0 01-.86.5H5.07a1 1 0 01-.86-.5H3.22m8.36.5H11.8m7.2.5h.01M15.74 21H12.93m3.81-5.5a1 1 0 00-.86-.5h.86a1 1 0 00.86.5l.85-1.87a1 1 0 01-.86-.5H14.13m0 7h.01Z"
                    />
                  </svg>
                </svg>
                <span className="text-xl font-bold text-primary">RescueAI</span>
              </div>
              <div className="hidden md:flex items-center gap-2">
                <span className="text-sm text-gray-500">v1.0.0</span>
              </div>
            </div>
          </div>
        </div>
      </nav>

      <div className="p-6">
        {/* Dashboard view when no conversation */}
        {!conversationId || messages.length === 0 ? (
          <div className="mt-12 text-center">
            <h2 className="text-2xl font-bold text-primary mb-4">
              Dellivery RescueAI
            </h2>
            <p className="text-gray-600 mb-8">
              AI-powered system for rescuing failed deliveries
            </p>
            <button
              onClick={startNewConversation}
              className="px-6 py-3 bg-primary text-white text-lg rounded hover:bg-primary/90"
            >
              Start Conversation
            </button>
          </div>
        ) : (
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 min-h-[500px]">
            <div className="p-4 border-b border-gray-200">
              <h2 className="text-xl font-bold text-primary">
                {awb ? `Delivery Rescue: ${awb}` : "RescueAI Chat"}
              </h2>
            </div>

            <div className="h-96 overflow-y-auto p-4 space-y-2" style={{ maxHeight: "400px" }}>
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`p-3 rounded ${msg.role === "agent" ? "bg-primary/10 text-primary" : "bg-gray-100 text-gray-900"}`}
                >
                  <div className="flex justify-end items-end gap-2">
                    {msg.role === "agent" && (
                      <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center text-sm">
                        <svg
                          className="w-4 h-4 text-gray-600"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M20 20L4 4M4 20L20 4"
                          />
                        </svg>
                        </div>
                      )}
                    {msg.role === "customer" && (
                      <div className="w-8 h-8 rounded-full bg-green-200 flex items-center justify-center text-sm">
                        <svg
                          className="w-4 h-4 text-gray-800"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                          />
                        </svg>
                        </div>
                      )}
                    </div>

                  <p className="break-words">{msg.text}</p>
                  {msg.intent && (
                    <p className="text-xs text-gray-500 mt-1">
                      Intent: {msg.intent}
                    </p>
                  )}
                </div>
              ))}
            </div>

            <div className="p-4 border-t border-gray-200 bg-white">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Type your message..."
                  className="flex-1 border rounded-l p-2 focus:outline-none focus:ring-2 focus:ring-primary"
                  disabled={loading}
                />
                <button
                  onClick={sendMessage}
                  className="px-4 py-2 bg-primary text-white text-sm rounded hover:bg-primary/90 disabled:opacity-50"
                  disabled={loading || !input.trim()}
                >
                  {loading ? "Sending..." : "Send"}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default CustomerChat