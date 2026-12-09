import { useState } from 'react'

export default function ExpenseForm({ onSubmit, submitLabel = "Add" }) {
  const [formData, setFormData] = useState({
    title: '',
    amount: '',
    category: '',
    date: '',
    note: ''
  })

  function handleChange(e) {
    setFormData({ ...formData, [e.target.name]: e.target.value })
  }

  function handleSubmit(e) {
    e.preventDefault() // This stops the page from refreshing!
    
    // Create the data to send to the backend
    const newExpense = {
      title: formData.title,
      amount: Number(formData.amount),
      category: formData.category,
      expense_date: formData.date, // Backend expects expense_date
      note: formData.note
    }

    onSubmit(newExpense) // Send it to AddExpense.jsx
  }

  return (
    <form onSubmit={handleSubmit} className="form-grid">
      <label>Title
        <input name="title" value={formData.title} onChange={handleChange} required placeholder="e.g. Lunch" />
      </label>
      <label>Amount
        <input name="amount" type="number" value={formData.amount} onChange={handleChange} required placeholder="Max 10,00,000" />
      </label>
      <label>Category
        <input name="category" value={formData.category} onChange={handleChange} required placeholder="e.g. Food" />
      </label>
      <label>Date
        <input name="date" type="date" value={formData.date} onChange={handleChange} required />
      </label>
      <label>Note
        <input name="note" value={formData.note} onChange={handleChange} placeholder="Optional" />
      </label>
      
      <button type="submit" className="btn primary">{submitLabel}</button>
    </form>
  )
}