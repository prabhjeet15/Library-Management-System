import StudentProfile from './student_profile.js';

const IssuedBooks = {
  template: `
    <div class="container mt-5">
      <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Issued Books</h2>
        <div>
          <button @click="goToDashboard" class="btn btn-primary mr-2">Dashboard</button>
          <button @click="logout" class="btn btn-danger">Logout</button>
        </div>
      </div>
      <div v-if="currentView === 'issuedBooks'">
        <table class="table table-hover mt-4">
          <thead>
            <tr>
              <th>Student</th>
              <th>Books</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="student in issuedBooks" :key="student.student.id">
              <td>
                <a @click.prevent="navigateToStudentProfile(student.student.id)" href="#">{{ student.student.username }}</a>
              </td>
              <td>
                <ul>
                  <li v-for="book in student.books" :key="book.id">
                    {{ book.book_name }} (Issued: {{ formatDate(book.issue_date) }}, Return: {{ formatDate(book.return_date) }})
                  </li>
                </ul>
              </td>
              <td>
                <button v-for="book in student.books" @click="revokeIssue(book.id)" class="btn btn-danger btn-sm">Revoke {{ book.book_name }}</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-if="error" class="alert alert-danger mt-4">{{ error }}</div>
      </div>
      <div v-if="currentView === 'studentProfile'">
        <student-profile :studentId="selectedStudentId" @back="showIssuedBooks"></student-profile>
      </div>
    </div>
  `,
  data() {
    return {
      issuedBooks: [],
      error: '',
      currentView: 'issuedBooks',
      selectedStudentId: null
    };
  },
  components: {
    'student-profile': StudentProfile
  },
  mounted() {
    this.fetchIssuedBooks();
  },
  methods: {
    async fetchIssuedBooks() {
      try {
        const res = await fetch('/api/issued_books');
        const data = await res.json();
        
        if (Array.isArray(data.students)) {
          this.issuedBooks = data.students;
        } else {
          this.error = 'No issued books data found.';
        }
      } catch (err) {
        this.error = 'Error fetching issued books. Please try again later.';
        console.error('Error fetching issued books:', err);
      }
    },
    async revokeIssue(issueId) {
      try {
        await fetch(`/api/revoke_issue/${issueId}`, { method: 'POST' });
        this.fetchIssuedBooks(); // Refresh data
      } catch (err) {
        console.error('Error revoking issue:', err);
        this.error = 'Error revoking issue. Please try again later.';
      }
    },
    navigateToStudentProfile(studentId) {
      this.selectedStudentId = studentId;
      this.currentView = 'studentProfile';
    },
    showIssuedBooks() {
      this.currentView = 'issuedBooks';
    },
    formatDate(date) {
      const options = { year: 'numeric', month: 'long', day: 'numeric' };
      return new Date(date).toLocaleDateString(undefined, options);
    },
    goToDashboard() {
      this.$router.push("/librarian_dashboard");
    },
    logout() {
      // Implement your logout logic here, e.g., clearing session or token
      fetch('/api/logout', { method: 'POST' })
        .then(response => {
          if (response.ok) {
            // Redirect to login page
            this.$router.push("/");
          } else {
            throw new Error('Failed to logout.');
          }
        })
        .catch(error => {
          console.error('Error logging out:', error);
          this.error = 'Failed to log out.';
        });
    }
  }
};

export default IssuedBooks;
