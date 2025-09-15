import React, { useState, useEffect } from "react";
import axios from "axios";
import SplitChart from "./SplitChart";

const API = "http://localhost:8001";

function App() {
  const [amount, setAmount] = useState(10000);
  const [externalId, setExternalId] = useState("pmt_demo_1");
  const [sender, setSender] = useState("Alice");
  const [response, setResponse] = useState(null);
  const [payments, setPayments] = useState([]);

  useEffect(() => {
    fetchPayments();
    const iv = setInterval(fetchPayments, 5000);
    return () => clearInterval(iv);
  }, []);

  const fetchPayments = async () => {
    try {
      const r = await axios.get(`${API}/payments`);
      setPayments(r.data.payments);
    } catch (e) {
      console.log("err", e);
    }
  };

  const handleSend = async () => {
    try {
      const r = await axios.post(`${API}/receive_payment`, {
        external_id: externalId,
        amount: Number(amount),
        currency: "INR",
        sender
      });
      setResponse(r.data);
      fetchPayments();
    } catch (e) {
      console.error(e);
      alert("Error: " + (e.response?.data?.detail || e.message));
    }
  };

  return (
    <div className="container">
      <h1>MicroPay Splitter — Demo</h1>
      <div className="card">
        <label>External ID</label>
        <input value={externalId} onChange={(e)=>setExternalId(e.target.value)} />
        <label>Amount</label>
        <input value={amount} onChange={(e)=>setAmount(e.target.value)} />
        <label>Sender</label>
        <input value={sender} onChange={(e)=>setSender(e.target.value)} />
        <button onClick={handleSend}>Send Payment (AI)</button>
      </div>

      {response && (
        <div className="card">
          <h3>Suggestion</h3>
          <pre>{JSON.stringify(response.suggestion, null, 2)}</pre>
          <h3>Distribution</h3>
          <pre>{JSON.stringify(response.distribution, null, 2)}</pre>
          <SplitChart data={response.suggestion} />
        </div>
      )}

      <div className="card">
        <h3>Payments</h3>
        <ul>
          {payments.map(p => (
            <li key={p.id}>{p.external_id} — {p.amount} — {p.status}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export default App;
