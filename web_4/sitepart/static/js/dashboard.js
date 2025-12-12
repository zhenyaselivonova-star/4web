const tableBody = document.querySelector('#competitionsTable tbody');
const sortField = document.querySelector('#sortField');
const sortOrder = document.querySelector('#sortOrder');
const reloadBtn = document.querySelector('#reloadBtn');

async function loadCompetitions() {
    reloadBtn.disabled = true;
    tableBody.innerHTML = '<tr><td colspan="10">Loading...</td></tr>';
    try {
        const params = new URLSearchParams({
            sort_by: sortField.value,
            order: sortOrder.value,
        });
        const response = await fetch(`/api/competitions?${params.toString()}`);
        if (!response.ok) {
            throw new Error('Failed to load competitions');
        }
        const { data } = await response.json();
        renderRows(data);
    } catch (error) {
        tableBody.innerHTML = `<tr><td colspan="10">${error.message}</td></tr>`;
    } finally {
        reloadBtn.disabled = false;
    }
}

function renderRows(rows) {
    if (!rows.length) {
        tableBody.innerHTML = '<tr><td colspan="10">No competitions found</td></tr>';
        return;
    }
    tableBody.innerHTML = rows
        .map(
            (row) => `
            <tr>
                <td>${row.id}</td>
                <td>${row.name}</td>
                <td>${row.year}</td>
                <td>${row.tier}</td>
                <td>${row.discipline}</td>
                <td>${row.location}</td>
                <td>${row.participants}</td>
                <td>${row.matches}</td>
                <td>${row.attendance}</td>
                <td>${row.prize_pool_musd}</td>
            </tr>`
        )
        .join('');
}

reloadBtn.addEventListener('click', loadCompetitions);
window.addEventListener('DOMContentLoaded', loadCompetitions);
