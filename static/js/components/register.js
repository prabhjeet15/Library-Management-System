const register = {
  template: `
    <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 66vh;">
      <form @submit.prevent="registerUser" style="border: 4px solid #ccc; padding: 20px; border-radius: 10px; max-width: 300px;">
        <h3 style="text-align: center;">User Registration</h3>
        <h4 style="text-align:center; color: green;">{{ successMessage }}</h4>
        <h4 style="text-align:center; color: red;">{{ errorMessage }}</h4>

        <label for="role" style="display: block; margin-bottom: 5px;">Select Role:</label>
        <select v-model="selectedRole" class="form-select mb-3">
          <option value="librarian">Librarian</option>
          <option value="student">Student</option>
        </select>
        
        <label for="email" style="display: block; margin-bottom: 5px;">Email:</label>
        <input type="email" v-model="email" required style="padding: 8px; border: 1px solid #ccc; border-radius: 5px; width: 100%; margin-bottom: 10px;" />
        
        <div class="mb-3">
          <label for="username" class="form-label">Username:</label>
          <input type="text" v-model="username" required class="form-control" id="username">
        </div>

        <div class="mb-3">
          <label for="password" class="form-label">Password:</label>
          <input type="password" v-model="password" required class="form-control" id="password">
        </div>
        
        <div class="mb-3">
          <label for="confirmPassword" class="form-label">Confirm Password:</label>
          <input type="password" v-model="confirmPassword" required class="form-control" id="confirmPassword">
        </div>

        <button type="submit" class="btn btn-primary">Register</button>
        <button type="button" class="btn btn-danger" @click="closeRegistrationForm">Close</button>
      </form>
    </div>
  `,
  data() {
    return {
      email: '',
      selectedRole: 'student',
      username: '',
      password: '',
      confirmPassword: '',
      successMessage: '',
      errorMessage: ''
    };
  },
  methods: {
    registerUser() {
      if (!this.username) {
        this.errorMessage = 'Username is required';
        this.successMessage = '';
        return;
      }
  
      if (this.password !== this.confirmPassword) {
        this.errorMessage = 'Passwords do not match';
        this.successMessage = '';
        return;
      }
  
      const userData = {
        email: this.email,
        role: this.selectedRole,
        username: this.username,
        password: this.password,
      };
  
      fetch('/api/register', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(userData),
      })
        .then(response => {
          if (!response.ok) {
            throw new Error('Registration failed');
          }
          return response.json();
        })
        .then(data => {
          this.successMessage = 'Registration successful!';
          this.errorMessage = '';
          this.$router.push("/");
        })
        .catch(error => {
          console.error('Registration failed:', error);
          this.errorMessage = error.message.includes('Librarian already registered') ? 
            'Librarian already registered' : 
            'Registration failed. Please try again.';
          this.successMessage = '';
        });
    },

    closeRegistrationForm() {
      this.$router.push("/");
    }
  },
};

export default register;
