import { createContext, useContext, useMemo, useState, useEffect } from 'react'

const ExpenseContext = createContext(null)
const API_URL = 'https://expense-tracker-api-g65h.onrender.com/expenses/'

export function ExpenseProvider({ children }) {
  const [expenses, setExpenses] = useState([])

  // 1. Fetch real data from the backend when the app loads
  useEffect(() => {
    fetch(API_URL)
      .then(res => res.json())
      .then(data => setExpenses(data))
      .catch(err => console.error("Error fetching expenses:", err))
  }, [])

  const value = useMemo(
    () => ({
      expenses,

      // 2. Send new expense to the backend
      async addExpense(expense) {
        try {
          const response = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(expense),
          })

          if (response.ok) {
            const savedExpense = await response.json()
            setExpenses((current) => [savedExpense, ...current])
          } else {
            console.error("Backend error: Could not save")
          }
        } catch (error) {
          console.error("Network error:", error)
        }
      },

      // 3. Update in the backend
      async updateExpense(id, updates) {
        try {
          const response = await fetch(`${API_URL}${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(updates),
          })
          if (response.ok) {
            setExpenses((current) =>
              current.map((item) => (item.id === Number(id) ? { ...item, ...updates } : item))
            )
          }
        } catch (error) {
          console.error(error)
        }
      },

      // 4. Delete in the backend
      async deleteExpense(id) {
        try {
          const response = await fetch(`${API_URL}${id}`, { method: 'DELETE' })
          if (response.ok) {
            setExpenses((current) => current.filter((item) => item.id !== Number(id)))
          }
        } catch (error) {
          console.error(error)
        }
      },

      getExpense(id) {
        return expenses.find((item) => item.id === Number(id))
      },
    }),
    [expenses],
  )

  return (
    <ExpenseContext.Provider value={value}>{children}</ExpenseContext.Provider>
  )
}

export function useExpenses() {
  const context = useContext(ExpenseContext)
  if (!context) {
    throw new Error('useExpenses must be used inside ExpenseProvider')
  }
  return context
}