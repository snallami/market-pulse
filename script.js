function movementClass(value) {
  if (value.startsWith('+')) return 'up';
  if (value.startsWith('-')) return 'down';
  return 'flat';
}

function renderRows(targetId, rows) {
  const body = document.getElementById(targetId);
  body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement('tr');
    const instrument = document.createElement('td');
    const link = document.createElement('a');
    link.href = row.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = row.name;
    instrument.append(link);
    tr.append(instrument);
    for (const [value, extra] of [[row.last, 'last'], [row.change, movementClass(row.change)], [row.change_percent, movementClass(row.change_percent)]]) {
      const cell = document.createElement('td');
      cell.className = `number ${extra}`;
      cell.textContent = value;
      tr.append(cell);
    }
    body.append(tr);
  }
}

async function loadSnapshot() {
  try {
    const response = await fetch('./data/latest.json', {cache: 'no-store'});
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (data.groups?.forex?.length !== 3 || data.groups?.treasury?.length !== 4 || !data.retrieved_at) throw new Error('Reference rates awaiting first update');
    renderRows('forex-rows', data.groups.forex);
    renderRows('treasury-rows', data.groups.treasury);
    document.getElementById('forex-date').textContent = `ECB · ${data.source_dates.ecb}`;
    document.getElementById('treasury-date').textContent = `U.S. TREASURY · ${data.source_dates.treasury}`;
    const date = new Date(data.retrieved_at);
    document.getElementById('snapshot-date').textContent = new Intl.DateTimeFormat('en-US', {month:'short', day:'numeric', year:'numeric', timeZone:'America/New_York'}).format(date);
    document.getElementById('snapshot-time').textContent = `Retrieved ${new Intl.DateTimeFormat('en-US', {hour:'numeric', minute:'2-digit', timeZoneName:'short', timeZone:'America/New_York'}).format(date)}`;
    document.getElementById('snapshot-status').textContent = 'Latest saved reference rates';
  } catch (error) {
    document.getElementById('error-banner').hidden = false;
    document.getElementById('snapshot-status').textContent = 'Reference rates awaiting update';
    console.error(error);
  }
}
loadSnapshot();
