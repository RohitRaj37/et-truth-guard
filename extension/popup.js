document.getElementById('analyzeBtn').addEventListener('click', async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  
  const result = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => document.body.innerText,
  });

  const pageText = result[0].result;
  const btn = document.getElementById('analyzeBtn');
  btn.innerText = "Analyzing Claims...";
  btn.disabled = true;

  try {
    const response = await fetch('http://127.0.0.1:8000/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: pageText })
    });

    const data = await response.json();

    document.getElementById('result').style.display = "block";
    const score = data.score;
    
    // Update Score & Meter
    document.getElementById('score').innerText = score;
    const bar = document.getElementById('riskBar');
    bar.style.width = score + "%";
    
    // Color Logic: Red for low credibility, Green for high
    bar.style.backgroundColor = score > 70 ? "#4caf50" : score > 40 ? "#ffc107" : "#f44336";
    
    document.getElementById('level').innerText = data.level;
    document.getElementById('explanation').innerText = data.explanation;
    
  } catch (error) {
    alert("Connection Error. Is main.py running?");
  } finally {
    btn.innerText = "Re-Analyze Page";
    btn.disabled = false;
  }
});