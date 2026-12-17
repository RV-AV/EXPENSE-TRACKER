
// =========================================
// YOUR OWN EXPENSE TRACKINGMIND
// =========================================


// Format amount in Indian Rupees
function formatCurrency(amount) {

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    }).format(amount);

}


// Format date
function formatDate(dateString) {

    const parts = dateString.split("-");

    return `${parts[2]}-${parts[1]}-${parts[0]}`;

}



// =========================================
// DISPLAY TRANSACTION WITH ACTIONS
// =========================================

function displayTransaction(transaction) {

    const transactionList =
        document.getElementById("transactionList");

    const row = document.createElement("tr");

    // Transaction name
    const nameCell = document.createElement("td");
    nameCell.textContent = transaction.name;

    // Category
    const categoryCell = document.createElement("td");
    categoryCell.textContent = transaction.category;

    // Date
    const dateCell = document.createElement("td");
    dateCell.textContent = formatDate(transaction.date);

    // Amount
    const amountCell = document.createElement("td");

    amountCell.className = transaction.type;

    const sign =
        transaction.type === "income" ? "+" : "-";

    amountCell.textContent =
        sign + formatCurrency(transaction.amount);

    // Actions
    const actionsCell = document.createElement("td");

    const editButton = document.createElement("button");
    editButton.textContent = "Edit";
    editButton.type = "button";

    editButton.addEventListener("click", function() {
        editTransaction(transaction);
    });

    const deleteButton = document.createElement("button");
    deleteButton.textContent = "Delete";
    deleteButton.type = "button";

    deleteButton.addEventListener("click", function() {
        deleteTransaction(transaction.id, row);
    });

    actionsCell.appendChild(editButton);
    actionsCell.appendChild(deleteButton);

    // Build row
    row.appendChild(nameCell);
    row.appendChild(categoryCell);
    row.appendChild(dateCell);
    row.appendChild(amountCell);
    row.appendChild(actionsCell);

    // Newest transaction first
    transactionList.appendChild(row);
}


// =========================================
// EDIT TRANSACTION
// =========================================

async function editTransaction(transaction) {

    const newName = prompt(
        "Enter transaction name:",
        transaction.name
    );

    if (newName === null) return;

    const newCategory = prompt(
        "Enter category:",
        transaction.category
    );

    if (newCategory === null) return;

    const newType = prompt(
        "Enter type: income or expense",
        transaction.type
    );

    if (newType === null) return;

    const newAmount = prompt(
        "Enter amount:",
        transaction.amount
    );

    if (newAmount === null) return;

    const newDate = prompt(
        "Enter date (YYYY-MM-DD):",
        transaction.date
    );

    if (newDate === null) return;

    if (
        !newName.trim() ||
        !newCategory.trim() ||
        !["income", "expense"].includes(newType.trim().toLowerCase()) ||
        !Number.isFinite(Number(newAmount)) ||
        Number(newAmount) <= 0 ||
        !/^\d{4}-\d{2}-\d{2}$/.test(newDate.trim())
    ) {
        alert("Please enter valid transaction details.");
        return;
    }

    try {

        const response = await fetch(
            `/api/transactions/${transaction.id}`,
            {
                method: "PUT",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    name: newName.trim(),
                    category: newCategory.trim(),
                    type: newType.trim().toLowerCase(),
                    amount: newAmount,
                    date: newDate.trim()
                })
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Update failed.");
        }

        alert("Transaction updated successfully!");

        // Reload updated transactions and totals
        await loadTransactions();
        await loadDashboardSummary();

    } catch (error) {

        console.error("Edit error:", error);
        alert(error.message);

    }
}


// =========================================
// DELETE TRANSACTION
// =========================================

async function deleteTransaction(transactionId, row) {

    const confirmDelete = confirm(
        "Are you sure you want to delete this transaction?"
    );

    if (!confirmDelete) return;

    try {

        const response = await fetch(
            `/api/transactions/${transactionId}`,
            {
                method: "DELETE"
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Delete failed.");
        }

        // Remove transaction from table
        row.remove();

        // Update totals
        await loadDashboardSummary();

        alert("Transaction deleted successfully!");

    } catch (error) {

        console.error("Delete error:", error);
        alert(error.message);

    }
}

// =========================================
// LOAD DASHBOARD SUMMARY
// =========================================

async function loadDashboardSummary() {

    // Do nothing if dashboard cards are not on this page
    const incomeElement = document.getElementById("income");
    const expenseElement = document.getElementById("expense");
    const balanceElement = document.getElementById("balance");

    if (!incomeElement || !expenseElement || !balanceElement) {
        return;
    }

    try {

        const response = await fetch("/api/dashboard-summary");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Unable to load dashboard.");
        }

        incomeElement.textContent = formatCurrency(data.total_income);
        expenseElement.textContent = formatCurrency(data.total_expense);
        balanceElement.textContent = formatCurrency(data.balance);

    } catch (error) {

        console.error("Dashboard Error:", error);
        alert("Unable to load dashboard summary.");

    }
}


// =========================================
// LOAD SAVED TRANSACTIONS
// =========================================

async function loadTransactions() {

    try {

        const response =
            await fetch("/api/transactions");

        const data = await response.json();

        if (!response.ok || !data.success) {

            throw new Error(
                data.message || "Unable to load transactions."
            );

        }


        const transactionList =
            document.getElementById("transactionList");


        // Clear previous transactions
        transactionList.innerHTML = "";


        // Display all saved transactions
        data.transactions.forEach(function(transaction) {

            displayTransaction(transaction);

        });


    } catch (error) {

        console.error("Transaction Loading Error:", error);

        alert("Unable to load your transactions.");

    }

}


// =========================================
// ADD NEW TRANSACTION
// =========================================

const transactionForm =
    document.getElementById("transactionForm");


if (transactionForm) {

    transactionForm.addEventListener(
        "submit",
        async function(event) {

            event.preventDefault();


            // Get form values
            const name =
                document.getElementById("name").value.trim();

            const type =
                document.getElementById("type").value;

            const category =
                document.getElementById("category").value.trim();

            const amount =
                document.getElementById("amount").value;

            const date =
                document.getElementById("date").value;


            // Validate fields
            if (!name || !type || !category || !amount || !date) {

                alert("Please fill in all transaction details.");

                return;

            }


            // Disable button while saving
            const submitButton =
                transactionForm.querySelector(
                    "button[type='submit']"
                );

            submitButton.disabled = true;

            submitButton.textContent = "Saving...";


            try {

                // Send transaction to Flask
                const response = await fetch(
                    "/api/transactions",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({

                            name: name,

                            type: type,

                            category: category,

                            amount: amount,

                            date: date

                        })

                    }
                );


                const data = await response.json();


                // Check response
                if (!response.ok || !data.success) {

                    throw new Error(
                        data.message || "Unable to save transaction."
                    );

                }


                // Refresh transaction list from database
                await loadTransactions();

                // Refresh dashboard totals
                await loadDashboardSummary();


                // Clear form
                transactionForm.reset();


                alert("Transaction added successfully!");


            } catch (error) {

                console.error("Transaction Error:", error);

                alert(error.message);


            } finally {

                // Enable button again
                submitButton.disabled = false;

                submitButton.textContent = "Add Transaction";

            }

        }
    );

}


// =========================================
// LOAD DATA WHEN DASHBOARD OPENS
// =========================================

document.addEventListener(
    "DOMContentLoaded",
    function() {

        // Load transactions only on the Transactions page
        if (document.getElementById("transactionList")) {
            loadTransactions();
        }

        // Load summary only on the Dashboard page
        if (document.getElementById("balance")) {
            loadDashboardSummary();
        }

        if (document.getElementById("recentTransactions")) {
            loadRecentTransactions();
        }

        if (document.getElementById("monthlyChart")) {
            loadMonthlyChart();
        }

        if (document.getElementById("categoryChart")) {
            loadCategoryChart();
        }


    }
);


// =========================================
// BUDGET MANAGEMENT
// =========================================

const budgetForm = document.getElementById("budgetForm");

if (budgetForm) {

    const currentDate = new Date();

    document.getElementById("budgetMonth").value =
        currentDate.getMonth() + 1;

    document.getElementById("budgetYear").value =
        currentDate.getFullYear();

    async function loadBudgets() {

        const month = document.getElementById("budgetMonth").value;
        const year = document.getElementById("budgetYear").value;

        try {

            const response = await fetch(
                `/api/budgets?month=${month}&year=${year}`
            );

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Unable to load budgets.");
            }

            document.getElementById("totalBudget").textContent =
                formatCurrency(data.total_budget);

            document.getElementById("totalSpent").textContent =
                formatCurrency(data.total_spent);

            document.getElementById("remainingBudget").textContent =
                formatCurrency(data.remaining_budget);

            const budgetList = document.getElementById("budgetList");
            budgetList.innerHTML = "";

            if (data.budgets.length === 0) {
                budgetList.textContent = "No budgets created for this month.";
                return;
            }

            data.budgets.forEach(function(budget) {

                const card = document.createElement("div");
                card.className = "card";

                const heading = document.createElement("h3");
                heading.textContent = budget.category;

                const details = document.createElement("p");
                details.textContent =
                    `${formatCurrency(budget.spent)} spent out of ${formatCurrency(budget.amount)}`;

                const progress = document.createElement("progress");
                progress.max = 100;
                progress.value = budget.percentage;
                progress.style.width = "100%";

                const remaining = document.createElement("p");
                remaining.textContent =
                    `${formatCurrency(budget.remaining)} remaining`;

                const removeButton = document.createElement("button");
                removeButton.type = "button";
                removeButton.textContent = "Delete Budget";

                removeButton.addEventListener("click", async function() {

                    if (!confirm("Delete this budget?")) return;

                    try {

                        const deleteResponse = await fetch(
                            `/api/budgets/${budget.id}`,
                            { method: "DELETE" }
                        );

                        const result = await deleteResponse.json();

                        if (!deleteResponse.ok || !result.success) {
                            throw new Error(result.message);
                        }

                        await loadBudgets();

                    } catch (error) {
                        alert(error.message || "Unable to delete budget.");
                    }

                });

                card.appendChild(heading);
                card.appendChild(details);
                card.appendChild(progress);
                card.appendChild(remaining);
                card.appendChild(removeButton);

                budgetList.appendChild(card);

            });

        } catch (error) {
            console.error("Budget error:", error);
            alert(error.message || "Unable to load budgets.");
        }
    }

    budgetForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const category =
            document.getElementById("budgetCategory").value.trim();

        const amount =
            document.getElementById("budgetAmount").value;

        const month =
            document.getElementById("budgetMonth").value;

        const year =
            document.getElementById("budgetYear").value;

        try {

            const response = await fetch("/api/budgets", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    category: category,
                    amount: amount,
                    month: month,
                    year: year
                })

            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Unable to create budget.");
            }

            alert("Budget created successfully!");

            document.getElementById("budgetCategory").value = "";
            document.getElementById("budgetAmount").value = "";

            await loadBudgets();

        } catch (error) {
            alert(error.message || "Unable to create budget.");
        }

    });

    document.getElementById("budgetMonth").addEventListener("change", loadBudgets);
    document.getElementById("budgetYear").addEventListener("change", loadBudgets);

    loadBudgets();
}


// =========================================
// DASHBOARD - RECENT TRANSACTIONS
// =========================================

async function loadRecentTransactions() {

    const recentList =
        document.getElementById("recentTransactions");

    // Run only on the Dashboard page
    if (!recentList) return;

    try {

        const response = await fetch("/api/transactions");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error("Unable to load recent transactions.");
        }

        recentList.innerHTML = "";

        // Show only the latest five transactions
        const recent = data.transactions.slice(0, 5);

        if (recent.length === 0) {

            recentList.innerHTML =
                '<tr><td colspan="4">No transactions yet.</td></tr>';

            return;
        }

        recent.forEach(function(transaction) {

            const row = document.createElement("tr");

            const name = document.createElement("td");
            name.textContent = transaction.name;

            const category = document.createElement("td");
            category.textContent = transaction.category;

            const date = document.createElement("td");
            date.textContent = formatDate(transaction.date);

            const amount = document.createElement("td");

            const sign =
                transaction.type === "income" ? "+" : "-";

            amount.textContent =
                sign + formatCurrency(transaction.amount);

            amount.className = transaction.type;

            row.appendChild(name);
            row.appendChild(category);
            row.appendChild(date);
            row.appendChild(amount);

            recentList.appendChild(row);

        });

    } catch (error) {

        console.error("Recent Transactions Error:", error);

        recentList.innerHTML =
            '<tr><td colspan="4">Unable to load transactions.</td></tr>';

    }

}



// =========================================
// MONTHLY INCOME VS EXPENSE CHART
// =========================================

async function loadMonthlyChart() {

    const canvas = document.getElementById("monthlyChart");

    if (!canvas) return;

    try {

        const response = await fetch("/api/monthly-summary");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error("Unable to load monthly summary.");
        }

        const months = [
            "Jan", "Feb", "Mar", "Apr",
            "May", "Jun", "Jul", "Aug",
            "Sep", "Oct", "Nov", "Dec"
        ];

        new Chart(canvas, {
            type: "bar",
            data: {
                labels: months,
                datasets: [
                    {
                        label: "Income",
                        data: data.monthly_data.map(item => item.income)
                    },
                    {
                        label: "Expenses",
                        data: data.monthly_data.map(item => item.expense)
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });

    } catch (error) {
        console.error("Monthly chart error:", error);
    }
}


// =========================================
// EXPENSE CATEGORY DOUGHNUT CHART
// =========================================

async function loadCategoryChart() {

    const canvas = document.getElementById("categoryChart");

    if (!canvas) return;

    try {

        const response = await fetch("/api/category-summary");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error("Unable to load category summary.");
        }

        new Chart(canvas, {
            type: "doughnut",
            data: {
                labels: data.categories.map(item => item.category),
                datasets: [{
                    label: "Expenses",
                    data: data.categories.map(item => item.amount)
                }]
            },
            options: {
                responsive: true
            }
        });

    } catch (error) {
        console.error("Category chart error:", error);
    }
}



// =========================================
// REPORTS PAGE
// =========================================

let currentReportData = null;

// Generate report
async function generateReport(startDate, endDate) {

    const url = `/api/reports?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`;

    try {
        const response = await fetch(url);
        const data = await response.json();

        if (!response.ok || !data.success) {
            alert(data.message || "Unable to generate report.");
            return;
        }

        currentReportData = data;

        // Update summary cards
        document.getElementById("reportIncome").textContent =
            formatCurrency(data.total_income);

        document.getElementById("reportExpense").textContent =
            formatCurrency(data.total_expense);

        document.getElementById("reportSavings").textContent =
            formatCurrency(data.net_savings);

        // Display category breakdown
        const categoryContainer =
            document.getElementById("reportCategoryBreakdown");

        if (data.categories.length === 0) {
            categoryContainer.innerHTML =
                "<p>No expenses found in this period.</p>";
        } else {
            categoryContainer.innerHTML = data.categories.map(item => `
                <div class="card">
                    <strong>${escapeReportText(item.category)}</strong>
                    <p>${formatCurrency(item.amount)}</p>
                </div>
            `).join("");
        }

        // Display transactions
        const transactionList =
            document.getElementById("reportTransactionList");

        if (data.transactions.length === 0) {
            transactionList.innerHTML =
                '<tr><td colspan="5">No transactions found.</td></tr>';
        } else {
            transactionList.innerHTML = data.transactions.map(item => `
                <tr>
                    <td>${escapeReportText(item.name)}</td>
                    <td>${escapeReportText(item.category)}</td>
                    <td>${escapeReportText(item.type)}</td>
                    <td>${formatDate(item.date)}</td>
                    <td>${formatCurrency(item.amount)}</td>
                </tr>
            `).join("");
        }

    } catch (error) {
        console.error("Report error:", error);
        alert("Something went wrong while generating the report.");
    }
}

// Escape user-entered text before displaying it as HTML
function escapeReportText(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// Handle report form
document.addEventListener("DOMContentLoaded", function () {

    const reportForm = document.getElementById("reportFilterForm");

    if (!reportForm) return;

    reportForm.addEventListener("submit", function (event) {
        event.preventDefault();

        const startDate = document.getElementById("startDate").value;
        const endDate = document.getElementById("endDate").value;

        if (!startDate || !endDate) {
            alert("Please select both dates.");
            return;
        }

        if (startDate > endDate) {
            alert("Start date cannot be after end date.");
            return;
        }

        generateReport(startDate, endDate);
    });

});



// =========================================
// DOWNLOAD REPORT AS CSV
// =========================================

function downloadReportCSV() {

    if (!currentReportData) {
        alert("Please generate a report before downloading.");
        return;
    }

    const headers = [
        "Name",
        "Category",
        "Type",
        "Date",
        "Amount"
    ];

    const rows = currentReportData.transactions.map(item => [
        item.name,
        item.category,
        item.type,
        item.date,
        item.amount
    ]);

    // Protect CSV cells and escape quotation marks
    function escapeCSV(value) {
        let text = String(value ?? "");

        // Prevent spreadsheet formula execution
        if (/^[=+\-@]/.test(text)) {
            text = "'" + text;
        }

        return `"${text.replace(/"/g, '""')}"`;
    }

    const csvContent = [
        headers.map(escapeCSV).join(","),
        ...rows.map(row => row.map(escapeCSV).join(","))
    ].join("\n");

    const blob = new Blob(
        ["\uFEFF" + csvContent],
        { type: "text/csv;charset=utf-8;" }
    );

    const downloadUrl = URL.createObjectURL(blob);

    const link = document.createElement("a");
    link.href = downloadUrl;
    link.download = "expense_report.csv";

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    URL.revokeObjectURL(downloadUrl);
}

// Connect CSV download button
document.addEventListener("DOMContentLoaded", function () {

    const downloadButton = document.getElementById("downloadReport");

    if (downloadButton) {
        downloadButton.addEventListener("click", downloadReportCSV);
    }

});
