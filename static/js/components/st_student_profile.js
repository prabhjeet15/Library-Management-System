const StudentProfile = {
    template: `
      <div class="container mt-5">
        <div class="d-flex justify-content-between align-items-center">
          <h2>Student Profile</h2>
          <button @click="goToDashboard" class="btn btn-primary mr-2">Dashboard</button>
          <button @click="logout" class="btn btn-danger">Logout</button>
        </div>
        <div v-if="student">
          <div v-if="editMode">
            <div class="form-group">
              <label for="username">Username</label>
              <input type="text" class="form-control" v-model="student.username" id="username">
            </div>
            <div class="form-group">
              <label for="password">Password</label>
              <input type="password" class="form-control" v-model="student.password" id="password">
            </div>
            <button @click="saveProfile" class="btn btn-success mt-3">Save</button>
            <button @click="editMode = false" class="btn btn-secondary mt-3">Cancel</button>
          </div>
          <div v-else>
            <p><strong>Username:</strong> {{ student.username }}</p>
            <button @click="editMode = true" class="btn btn-primary mt-3">Edit Profile</button>
            <button @click="deleteProfile" class="btn btn-danger mt-3">Delete Profile</button>
          </div>
        </div>
        <div v-if="error" class="alert alert-danger mt-4">{{ error }}</div>
      </div>
    `,
    data() {
      return {
        student: null,
        editMode: false,
        error: ''
      };
    },
    mounted() {
      this.fetchStudentProfile();
    },
    methods: {
      async fetchStudentProfile() {
        try {
          const res = await fetch('/api/student_profile');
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
      async saveProfile() {
        try {
          const res = await fetch(`/api/student_profile/${this.student.id}`, {
            method: 'PUT',
            headers: {
              'Content-Type': 'application/json'
            },
            body: JSON.stringify(this.student)
          });
          const data = await res.json();
          if (res.ok) {
            this.student = data.student;
            this.editMode = false;
          } else {
            this.error = 'Error updating profile. Please try again later.';
          }
        } catch (err) {
          this.error = 'Error updating profile. Please try again later.';
          console.error('Error updating profile:', err);
        }
      },
      async deleteProfile() {
        if (!confirm('Are you sure you want to delete your profile?')) return;
  
        try {
          const res = await fetch(`/api/student_profile/${this.student.id}`, {
            method: 'DELETE'
          });
          if (res.ok) {
            // Redirect to home page
            this.$router.push("/");
          } else {
            this.error = 'Error deleting profile. Please try again later.';
          }
        } catch (err) {
          this.error = 'Error deleting profile. Please try again later.';
          console.error('Error deleting profile:', err);
        }
      },
      async logout() {
        try {
          // Perform logout operation here, e.g., clearing session or token
          // For example, if you have a logout endpoint
          const res = await fetch('/api/logout', { method: 'POST' });
          if (res.ok) {
            this.$router.push("/"); // Redirect to home page
          } else {
            this.error = 'Error logging out. Please try again later.';
          }
        } catch (err) {
          this.error = 'Error logging out. Please try again later.';
          console.error('Error logging out:', err);
        }
      },
      goToDashboard() {
        this.$router.push("/student_dashboard");
      }    
    }
  };
  
  export default StudentProfile;
  