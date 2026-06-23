const StudentProfile = {
  props: ['studentId'],
  template: `
    <div class="container mt-5">
      <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Student Profile</h2>
        <button @click="logout" class="btn btn-danger">Logout</button>
      </div>
      <button @click="$emit('back')" class="btn btn-secondary mb-3">Back to Issued Books</button>
      <div v-if="student">
        <p><strong>Username:</strong> {{ student.username }}</p>
        <p><strong>Email:</strong> {{ student.email }}</p>
        <h3>Issued Books</h3>
        <ul>
          <li v-for="book in student.books" :key="book.id">
            {{ book.book_name }} (Issued: {{ formatDate(book.issue_date) }}, Return: {{ formatDate(book.return_date) }})
            <button @click="revokeAccess(book.id)" class="btn btn-warning btn-sm">Revoke Access</button>
          </li>
        </ul>
        <button @click="deleteProfile" class="btn btn-danger">Delete Profile</button>
      </div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
    </div>
  `,
  data() {
    return {
      student: null,
      error: ''
    };
  },
  mounted() {
    this.fetchStudentProfile();
  },
  methods: {
    async fetchStudentProfile() {
      try {
        const res = await fetch(`/api/student-profile/${this.studentId}`);
        const data = await res.json();
        
        if (data.student) {
          this.student = data.student;
        } else {
          this.error = 'No student profile found.';
        }
      } catch (err) {
        this.error = 'Error fetching student profile. Please try again later.';
        console.error('Error fetching student profile:', err);
      }
    },
    async revokeAccess(bookId) {
      try {
        const response = await fetch(`/api/books/${bookId}/revoke`, { method: 'POST' });
        if (!response.ok) throw new Error('Failed to revoke access');
        this.fetchStudentProfile(); // Refresh data
      } catch (error) {
        this.error = 'Error revoking access';
        console.error('Error revoking access:', error);
      }
    },
    async deleteProfile() {
      if (!confirm('Are you sure you want to delete this profile?')) return;

      try {
        const response = await fetch(`/api/student/${this.studentId}`, { method: 'DELETE' });
        if (!response.ok) throw new Error('Failed to delete profile');
        
        // Emit event to parent component to handle navigation or update
        this.$emit('profile-deleted', this.studentId);
      } catch (error) {
        this.error = 'Error deleting profile';
        console.error('Error deleting profile:', error);
      }
    },
    formatDate(date) {
      const options = { year: 'numeric', month: 'long', day: 'numeric' };
      return new Date(date).toLocaleDateString(undefined, options);
    },
    logout() {
      // Implement your logout logic here, e.g., clearing session or token
      fetch('/api/logout', { method: 'POST' })
        .then(response => {
          if (response.ok) {
            // Redirect to login page
            this.$router.push('/');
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

export default StudentProfile;
