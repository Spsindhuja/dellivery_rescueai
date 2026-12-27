import React, { useState, useEffect } from "react"
import { BrowserRouter, Route, Routes, Link, useNavigate } from "react-router-dom"
import "./tailwind.css"

// KPI Cards component
import KPICards from "./components/KPICards"
import ShipmentList from "./components/ShipmentList"
import Dashboard from "./pages/Dashboard"
import CustomerChat from "./pages/CustomerChat"
import NotFound from "./pages/NotFound"

// Navigation
const Nav = () => {
  const navigate = useNavigate()
  return (
    <div className="bg-white shadow-sm border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16l-4-4 4-4m0 0l6 6-6 6M13 16l1-1zm.76-5.24a7 7 0 01-9.9 0A7.001 7.001 0 012 7.07m15.06 0c.76 0 1.5.14 2.23.43a7.001 7.001 0 01.88 1.41l.41.41a7.001 7.001 0 01-1.41 1.42l-.41-.41A7.07 7.07 0 0117 16.07m0 0H6m13.94 0c-.76 0-1.5-.14-2.23-.43a7.001 7.001 0 00-1.88-1.41l-.41-.41a7.001 7.001 0 011.41-1.42l.41.41A7.07 7.07 0 017 16.07m0 0h13.94m-2.81 7h2.81m0-7H5.07m0 7h2.81m2.81-7h2.81m0 7H15.74m0 7l-2.81 2.81m2.81-2.81l2.81-2.81M15.74 21h2.81m2.81-7h2.81M10.94 4.5a1 1 0 01-.86-.5h.86a1 1 0 01.86.5l-.85 1.87a1 1 0 01-.86.5H5.07a1 1 0 01-.86-.5H3.22m8.36.5H11.8m7.2.5h.01M15.74 21H12.93m3.81-5.5a1 1 0 00-.86-.5h.86a1 1 0 00.86.5l.85-1.87a1 1 0 01-.86-.5H14.13m0 7h.01Z"/>
              </svg>
            </div>
            <span className="text-xl font-bold text-primary">RescueAI</span>
          </div>
          <nav className="hidden md:flex items-center gap-6">
            <Link to="/dashboard" className="text-gray-600 hover:text-primary transition-college">
              Dashboard
            </Link>
            <Link to="/chat" className="text-gray-600 hover:text-primary transition-college">
              Chat
            </Link>
          </nav>
        </div>
      </div>
    </div>
  )
}

// KPI Cards
KPICards = () => {
  const [kpis, setKPIs] = useState({
    total_ndr_shipments: "0",
    contacted_customers: "0",
    resolved_conversations: "0",
    rescued_shipments: "0",
    rto_confirmed: "0",
    rescue_percentage: "0%",
    average_resolution_time: "0h",
  })

  useEffect(() => {
    // Fetch KPIs from backend
    fetch("/api/operations/kpi-metrics")
      .then(res => res.json())
      .then(data => setKPIs(data))
      .catch(err => console.error("Failed to fetch KPIs:", err))
  }, [])

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
      <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
        <div className="text-sm text-gray-500">Total NDR Shipments</div>
        <div className="text-2xl font-bold text-primary">{kpis.total_ndr_shipments}</div>
      </div>
      <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
        <div className="text-sm text-gray-500">Contacted Customers</div>
        <div className="text-2xl font-bold text-primary">{kpis.contacted_customers}</div>
      </div>
      <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
        <div className="text-sm text-gray-500">Resolved Conversations</div>
        <div className="text-2xl font-bold text-primary">{kpis.resolved_conversations}</div>
      </div>
    </div>
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
        <div className="text-sm text-gray-500">Rescued Shipments</div>
        <div className="text-2xl font-bold text-success">{kpis.rescued_shipments}</div>
      </div>
      <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
        <div className="text-sm text-gray-500">RTO Confirmed</div>
        <div className="text-2xl font-bold text-danger">{kpis.rto_confirmed}</div>
      </div>
      <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
        <div className="text-sm text-gray-500">Rescue Percentage</div>
        <div className="text-2xl font-bold">{kpis.rescue_percentage}</div>
      </div>
      <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
        <div className="text-sm text-gray-500">Avg Resolution Time</div>
        <div className="text-2xl font-bold">{kpis.average_resolution_time}</div>
      </div>
    </div>
  )
}

// Shipment List
ShipmentList = () => {
  const [shipments, setShipments] = useState([])
  const [filters, setFilters] = useState({
    ndr_reason: "",
    status: "",
    language: "",
    search_awb: "",
  })

  useEffect(() => {
    fetch("/api/operations/shipments?" + new URLSearchParams(filters))
      .then(res => res.json())
      .then(data => setShipments(data))
      .catch(err => console.error("Failed to fetch shipments:", err))
  }, [filters])

  return (
    <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
      <div className="mb-4">
        <div className="text-sm text-gray-500 mb-2">Filters</div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <select
              className="border rounded p-2 w-full"
              onChange={(e) => setFilters({ ...filters, ndr_reason: e.target.value })}
            >
              <option value="">All NDR Reasons</option>
              <option value="customer_unreachable">Customer Unreachable</option>
              <option value="incorrect_address">Incorrect Address</option>
              <option value="customer_refuses_delivery">Customer Refuses</option>
              <option value="customer_says_did_not_order">Did Not Order</option>
              <option value="customer_unavailable">Customer Unavailable</option>
            </select>
          </div>
          <div>
            <select
              className="border rounded p-2 w-full"
              onChange={(e) => setFilters({ ...filters, language: e.target.value })}
            >
              <option value="">All Languages</option>
              <option value="english">English</option>
              <option value="hindi">Hindi</option>
              <option value="hinglish">Hinglish</option>
              <option value="tamil">Tamil</option>
            </select>
          </div>
          <div>
            <select
              className="border rounded p-2 w-full"
              onChange={(e) => setFilters({ ...filters, status: e.target.value })}
            >
              <option value="">All Statuses</option>
              <option value="contacted">Contacted</option>
              <option value="resolved">Resolved</option>
              <option value="rto_confirmed">RTO Confirmed</option>
              <option value="opted_out">Opted Out</option>
            </select>
          </div>
          <div>
            <input
              type="text"
              placeholder="Search AWB..."
              className="border rounded p-2 w-full"
              onChange={(e) => setFilters({ ...filters, search_awb: e.target.value })}
            />
          </div>
        </div>
      </div>

      {shipments.length === 0 ? (
        <div className="p-8 text-center text-gray-500">
          <svg className="w-12 h-12 mx-auto mb-3 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0m5 5l7-7m-7 7v-5a2 2 0 00-2-2H5m7 7H5m5-5a2 2 0 012 2v5m-7-7v5m3.5-3.5a2.5 2.5 0 010 5m0-5v5m-5.5 0a2.5 2.5 0 010 5m0-5h5m-5 0v5m3.5 5a2.5 2.5 0 005 0m-5-5-.508-.327L7.426 7.426m0 0L3.5 3.5m4.3 4.3l3.393-3.393m0-5l-5.732 5.732m0 0a7 7 0 00-9.91 0 7 7 0 009.91 0L15 6.268"/>
          </svg>
          <span>No shipments found</span>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider">AWB</th>
                <th className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider">Customer</th>
                <th className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider">NDR Reason</th>
                <th className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider">Status</th>
                <th className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider">Language</th>
                <th className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider">Last Activity</th>
                <th className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider">Action</th>
              </tr>
            </thead>
            <tbody>
              {shipments.map((shipment) => (
                <tr key={shipment.awb} className="hover:bg-gray-50">
                  <td className="px-6 py-4 font-medium">{shipment.awb}</td>
                  <td className="px-6 py-4">{shipment.customer_identifier}</td>
                  <td className="px-6 py-4">
                    <span className="px-2 py-1 text-xs rounded
                      {shipment.ndr_reason === "customer_unreachable" ? "bg-primary/10 text-primary"
                       : shipment.ndr_reason === "incorrect_address" ? "bg-warning/10 text-warning"
                       : shipment.ndr_reason === "customer_refuses_delivery" ? "bg-danger/10 text-danger"
                       : shipment.ndr_reason === "customer_says_did_not_order" ? "bg-info/10 text-info"
                       : "bg-gray-50"}">
                      {shipment.ndr_reason.replace("_", " ")}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span className="px-2 py-1 text-xs rounded
                      {shipment.status === "resolved" ? "bg-success/10 text-success"
                       : shipment.status === "rto_confirmed" ? "bg-danger/10 text-danger"
                       : "bg-gray-50"}">
                      {shipment.status}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span className="px-2 py-1 text-xs rounded
                      {shipment.language === "english" ? "bg-info/10 text-info"
                       : shipment.language === "hindi" ? "bg-primary/10 text-primary"
                       : shipment.language === "hinglish" ? "bg-warning/10 text-warning"
                       : "bg-gray-50"}">
                      {shipment.language}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500">{shipment.last_activity}</td>
                  <td className="px-6 py-4">
                    <div className="flex gap-2">
                      <button
                        className="px-3 py-1 text-sm text-primary hover:bg-primary/10 rounded"
                        onclick="takeover('{shipment.awb}')"
                      >
                        Takeover
                      </button>
                      <button
                        className="px-3 py-1 text-sm text-warning hover:bg-warning/10 rounded"
                        onclick="resumeAI('{shipment.awb}')"
                      >
                        Resume AI
                      </button>
                      <button
                        className="px-3 py-1 text-sm text-danger hover:bg-danger/10 rounded"
                        onclick="stopConv('{shipment.awb}')"
                      >
                        STOP
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

// Customer Chat Page
CustomerChat = () => {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState("")
  const [conversationId, setConversationId] = useState("")
  const [awb, setAwb] = useState("")
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  // Load conversation or start new one
  useEffect(() => {
    // Try to load existing conversation or start new
    // In full implementation, would check for existing conversation
    const storedId = localStorage.getItem("rescueai_conversation_id")
    if (storedId) {
      setConversationId(storedId)
    } else {
      // Start new conversation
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
    setMessages(prev => [...prev, { role: "customer", text: input }])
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
        setMessages(prev => {
          // Remove the customer message we just added
          const filtered = prev.slice(0, lastCustomerIndex)
          // Add all messages from the response (agent replies)
          const agentMessages = data.messages
              .filter((m: any) => m.role === "agent")
              .map((m: any) => ({ role: "agent", text: m.text }))
          return [...filtered, ...agentMessages]
        })
      }
    } catch (err) {
      console.error("Failed to send message:", err)
      // Add error message
      setMessages(prev => [...prev, {
        role: "agent",
        text: "Sorry, I'm having trouble processing your message. Please try again."
      }])
    } finally {
      setLoading(false)
    }
  }

  // Handle Enter key
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      sendMessage()
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Nav />

      <div className="max-w-7xl mx-auto p-6">
        {/* Dashboard page */}
        {conversationId && !messages.length ? (
          <Dashboard />
        ) : }

        {/* Chat page */}
        {conversationId && messages.length > 0 ? (
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 min-h-[500px]">
            <div className="p-4 border-b border-gray-200">
              <h2 className="text-xl font-bold text-primary">
                {awb ? `Delivery Rescue: ${awb}` : "RescueAI Chat"}
              </h2>
            </div>

              <div className="h-96 overflow-y-auto p-4 space-y-2" style={{maxHeight: '400px'}}>
                {messages.map((msg, idx) => (
                  <div
                    key={idx}
                    className={`p-3 rounded ${msg.role === "agent" ? "bg-primary/10 text-primary" : "bg-gray-100 text-gray-900"}`
                    }
                  >
                    <div className="flex justify-end items-end gap-2">
                      {msg.role === "agent" && (
                        <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center text-sm">
                          <svg className="w-4 h-4 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 20L4 4M4 20L20 4"/>
                          </svg>
                        </div>
                      )}
                      {msg.role === "customer" && (
                        <div className="w-8 h-8 rounded-full bg-green-200 flex items-center justify-center text-sm">
                          <svg className="w-4 h-4 text-gray-800" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/>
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
          </div>
        ) : }

        {/* No conversation state - show welcome */}
        {!conversationId ? (
          <div className="mt-12 text-center">
            <h2 className="text-2xl font-bold text-primary mb-4">Dellivery RescueAI</h2>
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
          <div className="hidden">
            <p>Conversation loading...</p>
          </div>
        )}
      </div>
    </div>
  )
}