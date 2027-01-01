const form = document.getElementById('form');
const question = document.getElementById('question');
const send = document.getElementById('send');
const status = document.getElementById('status');
const answer = document.getElementById('answer');

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  send.disabled = true;
  answer.textContent = '';
  status.textContent = 'Waiting for Grok';
  try {
    const response = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: question.value }),
    });
    const body = await response.json();
    if (!response.ok) {
      throw new Error(typeof body.detail === 'string' ? body.detail : 'Check your question and try again.');
    }
    answer.textContent = body.answer;
    status.textContent = body.complete ? '' : 'The answer was cut short. Ask for a shorter one.';
  } catch (error) {
    status.textContent = error.message;
  } finally {
    send.disabled = false;
  }
});
