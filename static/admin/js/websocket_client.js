// Create a WebSocket connection
const socket = new WebSocket('ws://127.0.0.1:8000/ws/chatbot/');

// Event handler for when the connection is opened
socket.onopen = function(event) {
    console.log('WebSocket connection opened.');
};

// Event handler for incoming messages
socket.onmessage = function(event) {
    const message = event.data;
    console.log('Received message:', message);
    // Handle the incoming message as needed
};

// Function to send a message to the server
function sendMessage(message) {
    socket.send(message);
    console.log('Sent message:', message);
}
