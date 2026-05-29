let categoryChart, trendChart;

// Load all data on page load
document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('expenseDate').valueAsDate = new Date();
    loadExpenses();
    loadStatistics();
    setupFormSubmit();
});

function setupFormSubmit() {
    document.getElementById('expenseForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const expense = {
            amount: parseFloat(document.getElementById('amount').value),
            category: document.getElementById('category').value,
            description: document.getElementById('description').value,
            expense_date: document.getElementById('expenseDate').value,
            payment_method: document.getElementById('paymentMethod').value
        };
        
        if (!expense.amount || !expense.category) {
            alert('Please fill required fields!');
            return;
        }
        
        await fetch('/api/expenses', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(expense)
        });
        
        document.getElementById('expenseForm').reset();
        document.getElementById('expenseDate').valueAsDate = new Date();
        loadExpenses();
        loadStatistics();
    });
}

async function loadExpenses() {
    const response = await fetch('/api/expenses');
    const expenses = await response.json();
    
    const tbody = document.getElementById('expensesList');
    tbody.innerHTML = expenses.map(exp => `
        <tr class="expense-row">
            <td>${exp.expense_date}</td>
            <td><span class="badge bg-primary">${exp.category}</span></td>
            <td>${exp.description || '-'}</td>
            <td class="text-danger fw-bold">₹${exp.amount.toFixed(2)}</td>
            <td><span class="badge bg-secondary">${exp.payment_method}</span></td>
            <td>
                <button class="btn btn-sm btn-danger" onclick="deleteExpense(${exp.id})">
                    <i class="fas fa-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

async function deleteExpense(id) {
    if (confirm('Are you sure?')) {
        await fetch(`/api/expenses/${id}`, {method: 'DELETE'});
        loadExpenses();
        loadStatistics();
    }
}

async function loadStatistics() {
    const response = await fetch('/api/statistics');
    const stats = await response.json();
    
    document.getElementById('totalExpenses').innerHTML = `₹${stats.total_expenses.toFixed(2)}`;
    document.getElementById('monthlyBudget').innerHTML = `₹${stats.monthly_budget.toFixed(2)}`;
    const remaining = stats.remaining;
    document.getElementById('remaining').innerHTML = `₹${remaining.toFixed(2)}`;
    document.getElementById('remaining').parentElement.parentElement.style.backgroundColor = 
        remaining < 0 ? '#dc3545' : '#ffc107';
    
    updateCharts(stats);
}

function updateCharts(stats) {
    // Category Chart
    const categories = stats.categories || [];
    const categoryLabels = categories.map(c => c.category);
    const categoryData = categories.map(c => c.total);
    
    if (categoryChart) categoryChart.destroy();
    categoryChart = new Chart(document.getElementById('categoryChart'), {
        type: 'pie',
        data: {
            labels: categoryLabels,
            datasets: [{
                data: categoryData,
                backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40']
            }]
        },
        options: { responsive: true, maintainAspectRatio: true }
    });
    
    // Trend Chart
    const daily = stats.daily_expenses || [];
    const dailyLabels = daily.map(d => d.date);
    const dailyData = daily.map(d => d.total);
    
    if (trendChart) trendChart.destroy();
    trendChart = new Chart(document.getElementById('trendChart'), {
        type: 'line',
        data: {
            labels: dailyLabels,
            datasets: [{
                label: 'Daily Expenses',
                data: dailyData,
                borderColor: '#36A2EB',
                backgroundColor: 'rgba(54, 162, 235, 0.2)'
            }]
        },
        options: { responsive: true, maintainAspectRatio: true }
    });
}

function showBudgetModal() {
    const modal = new bootstrap.Modal(document.getElementById('budgetModal'));
    modal.show();
}

async function updateBudget() {
    const budget = parseFloat(document.getElementById('newBudget').value);
    if (budget && budget > 0) {
        await fetch('/api/budget', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({budget: budget})
        });
        loadStatistics();
        bootstrap.Modal.getInstance(document.getElementById('budgetModal')).hide();
    }
}

// Auto refresh every 30 seconds
setInterval(() => {
    loadStatistics();
    loadExpenses();
}, 30000);