const LibrarianProfile = {
  template: `
    <div class="container mt-5">
      <div class="d-flex justify-content-between align-items-center">
        <h2>Librarian Profile</h2>
        <button @click="goToDashboard" class="btn btn-primary mr-2">Dashboard</button>
        <button @click="logout" class="btn btn-danger">Logout</button>
      </div>
      <div v-if="librarian">
        <div v-if="editMode">
          <div class="form-group">
            <label for="username">Username</label>
            <input type="text" class="form-control" v-model="librarian.username" id="username">
          </div>
          <div class="form-group">
            <label for="password">Password</label>
            <input type="password" class="form-control" v-model="librarian.password" id="password">
          </div>
          <button @click="saveProfile" class="btn btn-success mt-3">Save</button>
          <button @click="editMode = false" class="btn btn-secondary mt-3">Cancel</button>
        </div>
        <div v-else>
          <p><strong>Username:</strong> {{ librarian.username }}</p>
          <button @click="editMode = true" class="btn btn-primary mt-3">Edit Profile</button>
          <button @click="deleteProfile" class="btn btn-danger mt-3">Delete Profile</button>
        </div>
      </div>
      <div v-if="error" class="alert alert-danger mt-4">{{ error }}</div>
    </div>
  `,
  data() {
    return {
      librarian: null,
      editMode: false,
      error: ''
    };
  },
  mounted() {
    this.fetchLibrarianProfile();
  },
  methods: {
    async fetchLibrarianProfile() {
      try {
        const res = await fetch('/api/librarian_profile');
        const data = await res.json();
        if (data.librarian) {
          this.librarian = data.librarian;
        } else {
          this.error = 'No librarian profile found.';
        }
      } catch (err) {
        this.error = 'Error fetching librarian profile. Please try again later.';
        console.error('Error fetching librarian profile:', err);
      }
    },
    async saveProfile() {
      try {
        const res = await fetch(`/api/librarian_profile/${this.librarian.id}`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify(this.librarian)
        });
        const data = await res.json();
        if (res.ok) {
          this.librarian = data.librarian;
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
        const res = await fetch(`/api/librarian_profile/${this.librarian.id}`, {
          method: 'DELETE'
        });
        if (res.ok) {
          // Redirect to home.js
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
      this.$router.push("/librarian_dashboard");
    }    
  }
};

export default LibrarianProfile;
