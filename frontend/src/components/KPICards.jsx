import React, { useEffect, useState } from "react"

const KPICards = () => {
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
    fetch("/api/operations/kpi-metrics")
      .then((res) => res.json())
      .then((data) => setKPIs(data))
      .catch((err) => console.error("Failed to fetch KPIs:", err))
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

export default KPICards