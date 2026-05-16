let cart = [];

function addToCart(id, name, price, emoji) {
    const existing = cart.find(item => item.id === id);
    if (existing) {
        existing.quantity += 1;
    } else {
        cart.push({ id, name, price, emoji, quantity: 1 });
    }
    updateCartUI();
    showToast('Added ' + name + ' to cart!');
}

function removeFromCart(id) {
    cart = cart.filter(item => item.id !== id);
    updateCartUI();
}

function updateCartUI() {
    const container = document.getElementById('cart-items');
    const totalEl = document.getElementById('cart-total');
    const countEl = document.getElementById('cart-count');

    if (!container) return;

    if (cart.length === 0) {
        container.innerHTML = '<div class="text-center py-4"><i class="bi bi-cart" style="font-size:3rem;color:var(--gold);"></i><p class="mt-2 text-muted">Your cart is empty</p></div>';
        totalEl.textContent = '₹0';
        countEl.textContent = '0';
        return;
    }

    let html = '';
    let total = 0;
    let count = 0;

    cart.forEach(item => {
        const subtotal = item.price * item.quantity;
        total += subtotal;
        count += item.quantity;
        html += `
            <div class="cart-item">
                <span class="cart-item-img">${item.emoji}</span>
                <div class="cart-item-info">
                    <h6>${item.name}</h6>
                    <small>₹${item.price} × ${item.quantity} = ₹${subtotal}</small>
                    <div class="mt-1">
                        <button class="btn btn-sm btn-outline-gold" style="padding:2px 8px;font-size:0.7rem;" onclick="changeCartQty(${item.id}, -1)">-</button>
                        <span class="mx-2">${item.quantity}</span>
                        <button class="btn btn-sm btn-outline-gold" style="padding:2px 8px;font-size:0.7rem;" onclick="changeCartQty(${item.id}, 1)">+</button>
                    </div>
                </div>
                <button class="cart-item-remove" onclick="removeFromCart(${item.id})">&times;</button>
            </div>
        `;
    });

    container.innerHTML = html;
    totalEl.textContent = '₹' + total;
    countEl.textContent = count;
}

function changeCartQty(id, delta) {
    const item = cart.find(i => i.id === id);
    if (item) {
        item.quantity += delta;
        if (item.quantity <= 0) {
            removeFromCart(id);
        } else {
            updateCartUI();
        }
    }
}

function placeOrder() {
    const name = document.getElementById('customer-name').value.trim();
    const phone = document.getElementById('customer-phone').value.trim();

    if (!name) {
        showToast('Please enter your name');
        return;
    }

    if (cart.length === 0) {
        showToast('Your cart is empty');
        return;
    }

    const items = cart.map(item => ({
        id: item.id,
        name: item.name,
        price: item.price,
        quantity: item.quantity
    }));

    fetch('/order', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            customer_name: name,
            customer_phone: phone,
            items: items
        })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            showToast(data.message);
            cart = [];
            updateCartUI();
            document.getElementById('customer-name').value = '';
            document.getElementById('customer-phone').value = '';
        } else {
            showToast(data.message || 'Order failed');
        }
    })
    .catch(() => showToast('Something went wrong!'));
}

function showToast(message) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = 'toast-message';
    toast.innerHTML = '<i class="bi bi-check-circle-fill" style="color:#28c864;margin-right:8px;"></i> ' + message;

    container.appendChild(toast);

    setTimeout(() => {
        toast.style.transition = 'all 0.4s ease';
        toast.style.transform = 'translateX(100%)';
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 400);
    }, 2500);
}
