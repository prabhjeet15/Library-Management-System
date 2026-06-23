const ViewStudents = {
    template: `
      <div class="container mt-5">
        <div class="d-flex justify-content-between align-items-center mb-4">
          <button @click="goToDashboard" class="btn btn-primary">Dashboard</button>
          <button @click="logout" class="btn btn-danger">Logout</button>
        </div>
        <h2>All Students</h2>
        <div v-if="students.length">
          <table class="table table-hover mt-4">
            <thead>
              <tr>
                <th>Username</th>
                <th>Issued Books</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="student in students" :key="student.user_id">
                <td>{{ student.username }}</td>
                <td>{{ student.issuedBooksCount }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else>
          <p>No students found.</p>
        </div>
      </div>
    `,
    data() {
      return {
        students: [],
        error: ''
      };
    },
    methods: {
      async fetchStudents() {
        try {
          const res = await fetch('/api/students_with_issued_books');
          const data = await res.json();
          if (Array.isArray(data.students)) {
            this.students = data.students;
          } else {
            this.error = 'No students data found.';
          }
        } catch (err) {
          this.error = 'Error fetching students. Please try again later.';
          console.error('Error fetching students:', err);
        }
      },
      goToDashboard() {
        this.$router.push('/librarian_dashboard');
      },
      async logout() {
        try {
          await fetch('/api/logout', { method: 'POST' });
          this.$router.push('/');
        } catch (err) {
          console.error('Error logging out:', err);
          this.error = 'Error logging out. Please try again later.';
        }
      }
    },
    mounted() {
      this.fetchStudents();
    }
  };
  
  export default ViewStudents;
  