import React, { useState, useEffect } from "react"

const ShipmentList = () => {
  const [shipments, setShipments] = useState([])
  const [filters, setFilters] = useState({
    ndr_reason: "",
    language: "",
    status: "",
    search_awb: "",
  })

  useEffect(() => {
    let params = new URLSearchParams(filters)
    fetch("/api/operations/shipments?" + params)
      .then((res) => res.json())
      .then((data) => setShipments(data))
      .catch((err) => console.error("Failed to fetch shipments:", err))
  }, [filters])

  return (
    <div className="bg-white rounded-lg p-4 shadow-sm border border-gray-200">
      <div className="mb-4">
        <div className="text-sm text-gray-500 mb-2">Filters</div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <select
              className="border rounded p-2 w-full"
              onChange={(e) =>
                setFilters({ ...filters, ndr_reason: e.target.value })
              }
            >
              <option value="">All NDR Reasons</option>
              <option value="customer_unreachable">
                Customer Unreachable
              </option>
              <option value="incorrect_address">Incorrect Address</option>
              <option value="customer_refuses_delivery">
                Customer Refuses
              </option>
              <option value="customer_says_did_not_order">
                Did Not Order
              </option>
              <option value="customer_unavailable">Customer Unavailable</option>
            </select>
          </div>
          <div>
            <select
              className="border rounded p-2 w-full"
              onChange={(e) =>
                setFilters({ ...filters, language: e.target.value })
              }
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
              onChange={(e) =>
                setFilters({ ...filters, status: e.target.value })
              }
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
              onChange={(e) =>
                setFilters({ ...filters, search_awb: e.target.value })
              }
            />
          </div>
        </div>
      </div>

      {shipments.length === 0 ? (
        <div className="p-8 text-center text-gray-500">
          <svg
            className="w-12 h-12 mx-auto mb-3 opacity-50"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0m5 5l7-7m-7 7v-5a2 2 0 00-2-2H5m7 7H5m5-5a2 2 0 012 2v5m-7-7v5m3.5-3.5a2.5 2.5 0 010 5m0-5v5m-5.5 0a2.5 2.5 0 010 5m0-5h5m-5 0v5m3.5 5a2.5 2.5 0 005 0m-5-5-.508-.327L7.426 7.426m0 0L3.5 3.5m4.3 4.3l3.393-3.393m0-5l-5.732 5.732m0 0a7 7 0 00-9.91 0 7 7 0 009.91 0L15 6.268/"
            />
          </svg>
          <span>No shipments found</span>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th
                  className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider"
                >
                  AWB
                </th>
                <th
                  className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider"
                >
                  Customer
                </th>
                <th
                  className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider"
                >
                  NDR Reason
                </th>
                <th
                  className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider"
                >
                  Status
                </th>
                <th
                  className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider"
                >
                  Language
                </th>
                <th
                  className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider"
                >
                  Last Activity
                </th>
                <th
                  className="px-6 py-3 text-left text-xs font-medium font-gray-500 uppercase tracking-wider"
                >
                  Action
                </th>
              </tr>
            </thead>
            <tbody>
              {shipments.map((shipment) => (
                <tr
                  key={shipment.awb}
                  className="hover:bg-gray-50"
                >
                  <td className="px-6 py-4 font-medium">{shipment.awb}</td>
                  <td className="px-6 py-4">
                    {shipment.customer_identifier}
                  </td>
                  <td className="px-6 py-4">
                    <span
                      className="px-2 py-1 text-xs rounded
                        {shipment.ndr_reason === "customer_unreachable"
                          ? "bg-primary/10 text-primary"
                          : shipment.ndr_reason === "incorrect_address"
                          ? "bg-warning/10 text-warning"
                          : shipment.ndr_reason === "customer_refuses_delivery"
                          ? "bg-danger/10 text-danger"
                          : shipment.ndr_reason === "customer_says_did_not_order"
                          ? "bg-info/10 text-info"
                          : "bg-gray-50"}>
                      {shipment.ndr_reason.replace("_", " ")}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span
                      className="px-2 py-1 text-xs rounded
                        {shipment.status === "resolved"
                          ? "bg-success/10 text-success"
                          : shipment.status === "rto_confirmed"
                          ? "bg-danger/10 text-danger"
                          : "bg-gray-50"}>
                      {shipment.status}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span
                      className="px-2 py-1 text-xs rounded
                        {shipment.language === "english"
                          ? "bg-info/10 text-info"
                          : shipment.language === "hindi"
                          ? "bg-primary/10 text-primary"
                          : shipment.language === "hinglish"
                          ? "bg-warning/10 text-warning"
                          : "bg-gray-50"}>
                      {shipment.language}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500">
                    {shipment.last_activity}
                  </td>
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

export default ShipmentList