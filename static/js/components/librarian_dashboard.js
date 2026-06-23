const LibrarianDashboard = {
  template: `
    <div class="container mt-5">
      <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Welcome, {{ username }}!</h2>
        <button @click="logout" class="btn btn-primary">Logout</button>
      </div>
      <div class="row">
        <div class="col-md-3">
          <div class="card text-white bg-primary mb-3">
            <div class="card-header">Registered Students</div>
            <div class="card-body">
              <h5 class="card-title">{{ registeredStudents }}</h5>
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card text-white bg-success mb-3">
            <div class="card-header">Available Books</div>
            <div class="card-body">
              <h5 class="card-title">{{ availableBooks }}</h5>
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card text-white bg-warning mb-3">
            <div class="card-header">Issued Books</div>
            <div class="card-body">
              <h5 class="card-title">{{ issuedBooks }}</h5>
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card text-white bg-danger mb-3">
            <div class="card-header">Pending Approvals</div>
            <div class="card-body">
              <h5 class="card-title">{{ pendingApprovals }}</h5>
            </div>
          </div>
        </div>
      </div>
      <div class="mt-4">
        <h4>Book Requests</h4>
        <table class="table table-hover">
          <thead>
            <tr>
              <th>Request ID</th>
              <th>Student</th>
              <th>Book</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="request in bookRequests" :key="request.request_id">
              <td>{{ request.request_id }}</td>
              <td>{{ request.user.username }}</td>
              <td>{{ request.book.book_name }}</td>
              <td>
                <button @click="approveRequest(request)" class="btn btn-success btn-sm">Approve</button>
                <button @click="revokeRequest(request.request_id)" class="btn btn-danger btn-sm">Revoke</button>
                <button @click="deleteRequest(request.request_id)" class="btn btn-secondary btn-sm">Delete</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="mt-4">
        <button @click="navigateToIssuedBooks" class="btn btn-primary me-2 mb-2">Manage Issued Books</button>
        <button @click="navigateToManageBooks" class="btn btn-secondary me-2 mb-2">Manage Books</button>
        <button @click="navigateToViewStudents" class="btn btn-info me-2 mb-2">View Students</button>
        <button @click="navigateToLibrarianProfile" class="btn btn-info me-2 mb-2">Librarian Profile</button>
      </div>
    </div>
  `,
  data() {
    return {
      username: '',
      registeredStudents: 0,
      availableBooks: 0,
      issuedBooks: 0,
      pendingApprovals: 0,
      bookRequests: [],
      books:[],
      error: ''
    };
  },
  methods: {
    async fetchData() {
      try {
        console.log("Fetching current user data...");
        const userRes = await fetch('/api/current_user');
        const userData = await userRes.json();
        this.username = userData.username;

        console.log("Fetching counts...");
        const [studentsRes, booksRes, issuedRes, approvalsRes, requestsRes] = await Promise.all([
          fetch('/api/registered_students'),
          fetch('/api/available_books'),
          fetch('/api/count_issued_books'),
          fetch('/api/pending_approvals'),
          fetch('/api/book_requests'),
          
        ]);

        const studentsData = await studentsRes.json();
        const booksData = await booksRes.json();
        const issuedData = await issuedRes.json();
        const approvalsData = await approvalsRes.json();
        const requestsData = await requestsRes.json();
        

        this.registeredStudents = studentsData.count;
        this.availableBooks = booksData.count;
        this.issuedBooks = issuedData.count;
        this.pendingApprovals = approvalsData.count;
        this.bookRequests = requestsData.requests;
        this.books = booksData.books; // Store books data
        
        // Debugging statement: Check if booksData.books is an array
        console.log('Fetched books data:', Array.isArray(booksData.books) ? booksData.books : 'Fetched booksData.books is not an array or is undefined');
        
        
      } catch (err) {
        console.error('Error fetching data:', err);
        this.error = 'Error fetching data. Please try again later.';
      }
    },
    
    async deleteRequest(requestId) {
      try {
        console.log(`Deleting request ID: ${requestId}`);
        const response = await fetch(`/api/delete_request/${requestId}`, { method: 'DELETE' });
    
        if (response.ok) {
          // Remove the request from the list in the frontend
          this.bookRequests = this.bookRequests.filter(r => r.request_id !== requestId);
          this.pendingApprovals -= 1; // Update pending approvals count
        } else {
          const errorData = await response.json();
          this.error = errorData.error || 'Error deleting request. Please try again later.';
        }
      } catch (err) {
        console.error('Error deleting request:', err);
        this.error = 'Error deleting request. Please try again later.';
      }
    },

    /*async approveRequest(request) {
      try {
        console.log(`Approving request ID: ${request.request_id}`);
        await fetch(`/api/approve_request/${request.request_id}`, { method: 'POST' });

        // Remove the approved request from the list
        this.bookRequests = this.bookRequests.filter(r => r.request_id !== request.request_id);
        this.pendingApprovals -= 1; // Update pending approvals count
        
      } catch (err) {
        console.error('Error approving request:', err);
        this.error = 'Error approving request. Please try again later.';
      }
    }*/
      async approveRequest(request) {
        try {
            console.log(`Approving request ID: ${request.request_id}`);
            console.log('Request object:', request);  // Log the request object
    
            const response = await fetch(`/api/approve_request/${request.request_id}`, { method: 'POST' });
    
            if (response.ok) {
                // Remove the approved request from the list
                this.bookRequests = this.bookRequests.filter(r => r.request_id !== request.request_id);
                this.pendingApprovals -= 1; // Update pending approvals count
    
                // Find the corresponding book and update its status to 'Issued'
                const approvedBook = this.books.find(book => book.book_id === request.book.book_id);
                if (approvedBook) {
                    approvedBook.status = 'Issued';
                } else {
                    console.log('Book not found with the given ID:', request.book.book_id);
                }
    
            } else {
                const errorData = await response.json();
                this.error = errorData.error || 'Error approving request. Please try again later.';
            }
        } catch (err) {
            console.error('Error approving request:', err);
            this.error = 'Error approving request. Please try again later.';
        }
    },
      async revokeRequest(requestId) {
        try {
          console.log(`Revoking request ID: ${requestId}`);
          const response = await fetch(`/api/revoke_request/${requestId}`, { method: 'POST' });
      
          if (response.ok) {
            // Remove the revoked request from the list
            this.bookRequests = this.bookRequests.filter(r => r.request_id !== requestId);
            this.pendingApprovals -= 1; // Update pending approvals count
          } else {
            const errorData = await response.json();
            this.error = errorData.error || 'Error revoking request. Please try again later.';
          }
        } catch (err) {
          console.error('Error revoking request:', err);
          this.error = 'Error revoking request. Please try again later.';
        }
      },
    
    async logout() {
      try {
        console.log("Logging out...");
        await fetch('/api/logout', { method: 'POST' });
        this.$router.push('/');
      } catch (err) {
        console.error('Error logging out:', err);
        this.error = 'Error logging out. Please try again later.';
      }
    },
    navigateToIssuedBooks() {
      this.$router.push('/issued-books');
    },
    navigateToManageBooks() {
      this.$router.push('/manage-books');
    },
    navigateToViewStudents() {
      this.$router.push('/view-students');
    },
    navigateToLibrarianProfile() {
      this.$router.push('/librarian-profile');
    },
  },
  mounted() {
    this.fetchData();
  }
};

export default LibrarianDashboard;
