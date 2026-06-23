const StudentDashboard = {
  template: 
    `<div class="container mt-5">
      <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Welcome, {{ username }}!</h2>
        <button @click="logout" class="btn btn-primary">Logout</button>
      </div>
      <h3>Issued Books</h3>
      <ul class="list-group mb-3">
        <li class="list-group-item" v-for="book in issuedBooks" :key="book.book_id" :class="{'list-group-item-warning': isNearReturnDate(book.return_date)}">
          {{ book.book_name }} (Issued: {{ formatDate(book.issue_date) }}, Return: {{ formatDate(book.return_date) }})
          <button @click="returnBook(book.book_id)" class="btn btn-danger btn-sm float-right">Return</button>
          <button @click="viewFeedback(book.book_id)" class="btn btn-info btn-sm float-right mr-2">View Feedback</button>
          <button @click="provideFeedback(book.book_id)" class="btn btn-primary btn-sm float-right mr-2">Provide Feedback</button>
          <button @click="viewBook(book.book_id)" class="btn btn-secondary btn-sm float-right mr-2">View Book</button> <!-- View Book button -->
        </li>
      </ul>
      <h3>Search Books</h3>
      <input v-model="searchQuery" placeholder="Search by book name, section or author" class="form-control mb-3">
      <button @click="searchBooks" class="btn btn-primary mb-3">Search</button>
      <ul class="list-group">
        <li class="list-group-item" v-for="book in searchResults" :key="book.book_id">
          {{ book.book_name }} by {{ book.authors }}
          <button @click="addToCart(book.book_id)" class="btn btn-success btn-sm float-right">Add to Cart</button>
        </li>
      </ul>
      <div v-if="error" class="alert alert-danger mt-3">{{ error }}</div>
      <div v-if="isLoading" class="alert alert-info mt-3">Loading...</div>
      <h3>Notifications</h3>
      <ul class="list-group mb-3">
        <li class="list-group-item" v-for="notification in notifications" :key="notification.id">
          {{ notification.message }}
        </li>
      </ul>
      <button @click="fetchNotifications" class="btn btn-info">Refresh Notifications</button>
      <button @click="navigateToStudentProfile" class="btn btn-secondary mb-3">Profile</button>
      <div v-if="showProvideFeedback">
        <h3>Provide Feedback for {{ feedbackBookName }}</h3>
        <label>Rating:</label>
        <select v-model="feedback.rating" class="form-control mb-3">
          <option v-for="rating in [1, 2, 3, 4, 5]" :value="rating">{{ rating }}</option>
        </select>
        <label>Comment:</label>
        <textarea v-model="feedback.comment" class="form-control mb-3"></textarea>
        <button @click="submitFeedback" class="btn btn-primary">Submit Feedback</button>
        <button @click="cancelFeedback" class="btn btn-secondary">Cancel</button>
      </div>
      <div v-if="showViewFeedback">
        <h3>Feedback for {{ feedbackBookName }}</h3>
        <ul class="list-group mb-3">
          <li class="list-group-item" v-for="fb in feedbackList" :key="fb.feedback_id">
            <strong>{{ fb.user.username }}:</strong> {{ fb.rating }} stars<br>
            {{ fb.comment }}
          </li>
        </ul>
        <button @click="closeFeedback" class="btn btn-secondary">Close</button>
      </div>
    </div>`,
  data() {
    return {
      username: '',
      issuedBooks: [],
      searchQuery: '',
      searchResults: [],
      error: '',
      isLoading: false,
      notifications: [],
      profile: {
        username: '',
      },
      showProvideFeedback: false,
      showViewFeedback: false,
      feedbackBookId: null,
      feedbackBookName: '',
      feedback: {
        rating: 1,
        comment: ''
      },
      feedbackList: []
    };
  },
  mounted() {
    this.fetchUsername();
    this.fetchIssuedBooks();
    this.fetchNotifications();
  },
  methods: {
    async fetchUsername() {
      try {
        const res = await fetch('/api/current_user');
        if (!res.ok) throw new Error('Error fetching username.');
        const data = await res.json();
        this.username = data.username;
      } catch (err) {
        this.error = err.message || 'Error fetching username.';
      }
    },
    async fetchIssuedBooks() {
      try {
        const res = await fetch('/api/student_issued_books');
        if (!res.ok) throw new Error(`Error fetching issued books: ${res.statusText}`);
        const data = await res.json();
        //this.issuedBooks = data.books;
        this.issuedBooks = data.books.map(book => ({
          ...book,
          view_book: book.view_book || ''
       }));
      } catch (err) {
        this.error = err.message || 'Error fetching issued books.';
      }
    },
    async searchBooks() {
      try {
        const res = await fetch(`/api/student_search_books?query=${encodeURIComponent(this.searchQuery)}`);
        if (!res.ok) throw new Error(`Error searching books: ${res.statusText}`);
        const data = await res.json();
        this.searchResults = data.books;
      } catch (err) {
        this.error = err.message || 'Error searching books.';
      }
    },
    async addToCart(bookId) {
      try {
        const res = await fetch('/api/add_to_cart', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ book_id: bookId })
        });
        if (!res.ok) throw new Error(`Error adding book to cart: ${res.statusText}`);
        const data = await res.json();
        if (data.message) alert(data.message);
      } catch (err) {
        this.error = err.message || 'Error adding book to cart.';
      }
    },
    async fetchNotifications() {
      try {
        const res = await fetch('/api/notifications');
        if (!res.ok) throw new Error(`Error fetching notifications: ${res.statusText}`);
        const data = await res.json();
        this.notifications = data.notifications;
      } catch (err) {
        this.error = err.message || 'Error fetching notifications.';
      }
    },
    navigateToStudentProfile() {
      this.$router.push('/student_profile');
    },
    logout() {
      fetch('/api/logout', { method: 'POST' })
        .then(response => {
          if (response.ok) {
            this.$router.push("/");
          } else {
            this.error = 'Error logging out.';
          }
        })
        .catch(() => {
          this.error = 'Error logging out.';
        });
    },
    async returnBook(bookId) {
      try {
        const res = await fetch(`/api/student_issued_books/${bookId}/return`, { method: 'POST' });
        if (!res.ok) throw new Error(`Error returning book: ${res.statusText}`);
        const data = await res.json();
        alert(data.message);
        this.fetchIssuedBooks();
      } catch (err) {
        this.error = err.message || 'Error returning book.';
      }
    },
    isNearReturnDate(date) {
      const returnDate = new Date(date);
      const today = new Date();
      const diffDays = (returnDate - today) / (1000 * 60 * 60 * 24);
      return diffDays <= 2;
    },
    formatDate(date) {
      const options = { year: 'numeric', month: 'long', day: 'numeric' };
      return new Date(date).toLocaleDateString(undefined, options);
    },
    provideFeedback(bookId) {
      this.feedbackBookId = bookId;
      const book = this.issuedBooks.find(b => b.book_id === bookId);
      this.feedbackBookName = book ? book.book_name : '';
      this.showProvideFeedback = true;
    },
    async submitFeedback() {
      try {
        const res = await fetch('/api/feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            book_id: this.feedbackBookId, 
            rating: this.feedback.rating, 
            comment: this.feedback.comment 
          })
        });
        if (!res.ok) throw new Error(`Error submitting feedback: ${res.statusText}`);
        const data = await res.json();
        alert(data.message);
        this.showProvideFeedback = false;
        this.feedback = { rating: 1, comment: '' };
      } catch (err) {
        this.error = err.message || 'Error submitting feedback.';
      }
    },
    cancelFeedback() {
      this.showProvideFeedback = false;
      this.feedback = { rating: 1, comment: '' };
    },
    async viewFeedback(bookId) {
      try {
        const res = await fetch(`/api/feedback/${bookId}`);
        if (!res.ok) throw new Error(`Error fetching feedback: ${res.statusText}`);
        const data = await res.json();
        this.feedbackList = data.feedback;
        const book = this.issuedBooks.find(b => b.book_id === bookId);
        this.feedbackBookName = book ? book.book_name : '';
        this.showViewFeedback = true;
      } catch (err) {
        this.error = err.message || 'Error fetching feedback.';
      }
    },
    closeFeedback() {
      this.showViewFeedback = false;
    },
    async viewBook(bookId) {
      try {
        const book = this.issuedBooks.find(b => b.book_id === bookId);
        if (book && book.view_book) {
          window.open(book.view_book, '_blank');
        } else {
          this.error = 'Book link not found.';
        }
      } catch (err) {
        this.error = err.message || 'Error viewing book.';
      }
    }
  }
};

// Embedded CSS styles
const styles = 
  `.container {
    max-width: 800px;
    margin: auto;
  }
  .btn-group {
    margin-left: 10px;
  }
  .form-control {
    border-radius: 0.25rem;
  }
  .list-group-item-warning {
    background-color: #fff3cd;
    border-color: #ffeeba;
  }
  .list-group-item {
    border-radius: 0.25rem;
    margin-bottom: 10px;
  }
  .btn-secondary {
    background-color: #6c757d;
    border-color: #6c757d;
  }
  .btn-danger {
    background-color: #dc3545;
    border-color: #dc3545;
  }
  .btn-info {
    background-color: #17a2b8;
    border-color: #17a2b8;
  }
  .btn-primary {
    background-color: #007bff;
    border-color: #007bff;
  }
  .btn-success {
    background-color: #28a745;
    border-color: #28a745;
  }
  .alert-danger {
    background-color: #f8d7da;
    border-color: #f5c6cb;
    color: #721c24;
  }
  .alert-info {
    background-color: #d1ecf1;
    border-color: #bee5eb;
    color: #0c5460;
  }
  .btn-group > .btn {
    border-radius: 0.25rem;
  }
  .mb-3 {
    margin-bottom: 1rem !important;
  }`;

const styleElement = document.createElement('style');
styleElement.textContent = styles;
document.head.appendChild(styleElement);

export default StudentDashboard;
