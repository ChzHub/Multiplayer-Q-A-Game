const email = document.getElementById('email');
const msg = document.getElementById('emailMsg');
const btn = document.getElementById('registerBtn');
if (email) {
  email.addEventListener('input', async () => {
    const value = email.value.trim();
    if (!value.includes('@')) {
      msg.textContent = 'Please enter a valid email.';
      msg.style.color = 'red';
      btn.disabled = true;
      return;
    }
    const res = await fetch(`/check-email?email=${encodeURIComponent(value)}`);
    const data = await res.json();
    if (data.available) {
      msg.textContent = 'Email is available.';
      msg.style.color = 'green';
      btn.disabled = false;
    } else {
      msg.textContent = 'Email already exists.';
      msg.style.color = 'red';
      btn.disabled = true;
    }
  });
}
