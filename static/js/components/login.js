const login = {
  props: ['isLibrarian'],
  template: `
    <div>
      <h1 style="text-align: center; margin-top: 20px;">Library Management System</h1>
      <div style="max-width: 300px; margin: 20px auto;">
        <label for="role">Select Role:</label>
        <select v-model="selectedRole" class="form-select mb-3">
          <option value="librarian">Librarian</option>
          <option value="student">Student</option>
        </select>
        
        <div class="mb-3">
          <label :for="usernameField" class="form-label">{{ usernameLabel }}</label>
          <input type="text" v-model="formData.username" class="form-control" :id="usernameField">
        </div>
        
        <div class="mb-3">
          <label for="password" class="form-label">Password:</label>
          <input type="password" v-model="formData.password" class="form-control" id="password">
        </div>
        
        <div class="d-grid gap-2">
          <button @click="loginUser" class="btn btn-primary" type="button">Login</button>
          <router-link :to="{ path: '/register' }" class="btn btn-secondary">Register</router-link>
          <button class="btn btn-danger" type="button" @click="closeModal">Close</button>
        </div>
        
        <div v-if="err" class="alert alert-danger mt-3" role="alert">
          {{ err }}
        </div>
      </div>
    </div>
  `,
  data() {
    return {
      formData: {
        username: '',
        password: ''
      },
      selectedRole: this.isLibrarian ? 'librarian' : 'student',
      err: ''
    };
  },
  computed: {
    usernameLabel() {
      return this.selectedRole === 'librarian' ? 'Librarian Username' : 'Student Username';
    },
    usernameField() {
      return this.selectedRole === 'librarian' ? 'librarianUsername' : 'studentUsername';
    }
  },
  methods: {
    async loginUser() {
      try {
        const response = await fetch('/api/login', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            username: this.formData.username,
            password: this.formData.password,
            role: this.selectedRole
          })
        });

        if (response.ok) {
          const data = await response.json();
          const userRole = data.role;

          if (userRole === 'librarian') {
            this.$router.push("/librarian_dashboard");
          } else if (userRole === 'student') {
            this.$router.push("/student_dashboard");
          } else {
            this.err = 'Invalid role received. Please contact the administrator.';
          }
        } else {
          const errorData = await response.json();
          this.err = errorData.error || "Invalid Login Credentials, Try again.";
        }
      } catch (error) {
        console.error('Error during login:', error);
        this.err = 'An unexpected error occurred. Please try again later.';
      }
    },
    closeModal() {
      this.$router.push("/");
    }
  }
};

export default login;
