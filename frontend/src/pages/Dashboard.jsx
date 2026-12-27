import React, { useEffect } from "react"
import KPICards from "../components/KPICards"
import ShipmentList from "../components/ShipmentList"

const Dashboard = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto p-6">
        <NavBar />

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* KPI Cards Column */}
          <div>
            <h2 className="text-xl font-bold text-primary mb-4">
              Key Metrics
            </h2>
            <KPICards />
          </div>

          {/* Shipments List Column */}
          <div>
            <h2 className="text-xl font-bold text-primary mb-4">
              Shipments Management
            </h2>
            <ShipmentList />
          </div>
        </div>
      </div>
    </div>
  )
}

// Simple navbar component
const NavBar = () => {
  return (
    <nav className="bg-white shadow-sm border-b border-gray-200 mb-6">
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
            </div>
            <span className="text-xl font-bold text-primary">RescueAI</span>
          </div>
          <div className="hidden md:flex items-center gap-2">
            <span className="text-sm text-gray-500">v1.0.0</span>
          </div>
        </div>
      </div>
    </nav>
  )
}

export default Dashboard