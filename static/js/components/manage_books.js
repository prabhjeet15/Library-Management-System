const ManageBooks = {
  template: `
    <div class="container mt-5">
      <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Manage Books</h2>
        <div>
          <button @click="goToLibrarianDashboard" class="btn btn-secondary mr-2">Librarian Dashboard</button>
          
        <button @click="logout" class="btn btn-danger">Logout</button>
        </div>
      </div>

      <div class="mb-4">
        <input v-model="searchQuery" type="text" class="form-control" placeholder="Search by book name, section name, or author(s)">
        <button @click="searchBooks" class="btn btn-primary mt-2">Search</button>
      </div>
      <div class="mb-4">
        <button @click="showAddBookModal" class="btn btn-primary mr-2">Add Book</button>
        <button @click="showAddSectionModal" class="btn btn-secondary">Add Section</button>
      </div>

      <div v-if="error" class="alert alert-danger">{{ error }}</div>

      <div v-if="books.length > 0">
        <h4>Books</h4>
        <table class="table table-hover mt-4">
          <thead>
            <tr>
              <th>Book Name</th>
              <th>Section</th>
              <th>Authors</th>
              <th>Publish Year</th>
              <th>Status</th>
              <th>Description</th>
              <th>Cover Page</th>
              <th>View Book</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="book in books" :key="book.book_id">
              <td>{{ book.book_name }}</td>
              <td>{{ getSectionName(book.section_id) }}</td>
              <td>{{ book.authors }}</td>
              <td>{{ book.publish_year }}</td>
              <td>{{ book.status }}</td>
              <td>{{ book.description }}</td>
              <td><img :src="book.cover_page" alt="Cover Page" class="img-thumbnail" style="max-width: 100px;"></td>
              <td><button @click="openBook(book.view_book)" class="btn btn-primary btn-sm">View Book</button></td>
              <td>
                <button @click="showEditBookModal(book)" class="btn btn-warning btn-sm">Edit</button>
                <button @click="deleteBook(book.book_id)" class="btn btn-danger btn-sm">Delete</button>
                <button @click="viewFeedback(book.book_id)" class="btn btn-info btn-sm">View Feedback</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="sections.length > 0">
        <h4>Sections</h4>
        <table class="table table-hover mt-4">
          <thead>
            <tr>
              <th>Section Name</th>
              <th>Description</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="section in sections" :key="section.section_id">
              <td>{{ section.section_name }}</td>
              <td>{{ section.section_description }}</td>
              <td>
                <button @click="showEditSectionModal(section)" class="btn btn-warning btn-sm">Edit</button>
                <button @click="deleteSection(section.section_id)" class="btn btn-danger btn-sm">Delete</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Add Book Modal -->
      <div v-if="showBookModal" class="modal fade show" tabindex="-1" role="dialog" style="display: block;">
        <div class="modal-dialog" role="document">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">{{ editingBook ? 'Edit Book' : 'Add Book' }}</h5>
              <button type="button" class="close" @click="closeBookModal">&times;</button>
            </div>
            <div class="modal-body">
              <form @submit.prevent="saveBook">
                <div class="form-group">
                  <label for="bookName">Book Name</label>
                  <input v-model="currentBook.book_name" type="text" id="bookName" class="form-control" required>
                </div>
                <div class="form-group">
                  <label for="bookSection">Section</label>
                  <select v-model="currentBook.section_id" id="bookSection" class="form-control" required>
                   <option v-for="section in sections" :key="section.section_id" :value="section.section_id">
                      {{ section.section_name }}
                    </option>
                  </select>
                </div>
                <div class="form-group">
                  <label for="bookAuthors">Authors</label>
                  <input v-model="currentBook.authors" type="text" id="bookAuthors" class="form-control" required>
                </div>
                <div class="form-group">
                  <label for="publishYear">Publish Year</label>
                  <input v-model="currentBook.publish_year" type="number" id="publishYear" class="form-control" required>
                </div>
                <div class="form-group">
                  <label for="bookDescription">Description</label>
                  <textarea v-model="currentBook.description" id="bookDescription" class="form-control" required></textarea>
                </div>
                <div class="form-group">
                  <label for="coverPage">Cover Page URL</label>
                  <input v-model="currentBook.cover_page" type="text" id="coverPage" class="form-control">
                </div>
                <div class="form-group">
                  <label for="viewBook">View Book Link</label>
                  <input v-model="currentBook.view_book" type="text" id="viewBook" class="form-control" required>
                </div>
                <button type="submit" class="btn btn-primary">{{ editingBook ? 'Update' : 'Add' }}</button>
              </form>
            </div>
          </div>
        </div>
      </div>

      <!-- Add Section Modal -->
      <div v-if="showSectionModal" class="modal fade show" tabindex="-1" role="dialog" style="display: block;">
        <div class="modal-dialog" role="document">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">{{ editingSection ? 'Edit Section' : 'Add Section' }}</h5>
              <button type="button" class="close" @click="closeSectionModal">&times;</button>
            </div>
            <div class="modal-body">
              <form @submit.prevent="saveSection">
                <div class="form-group">
                  <label for="sectionName">Section Name</label>
                  <input v-model="currentSection.section_name" type="text" id="sectionName" class="form-control" required>
                </div>
                <div class="form-group">
                  <label for="sectionDescription">Description</label>
                  <textarea v-model="currentSection.section_description" id="sectionDescription" class="form-control" required></textarea>
                </div>
                <button type="submit" class="btn btn-primary">{{ editingSection ? 'Update' : 'Add' }}</button>
              </form>
            </div>
          </div>
        </div>
      </div>

      <!-- Feedback Modal -->
      <div v-if="showFeedbackModal" class="modal fade show" tabindex="-1" role="dialog" style="display: block;">
        <div class="modal-dialog" role="document">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">Feedback for {{ feedbackBookName }}</h5>
              <button type="button" class="close" @click="closeFeedbackModal">&times;</button>
            </div>
            <div class="modal-body">
              <div v-if="feedback.length > 0">
                <div v-for="fb in feedback" :key="fb.feedback_id" class="feedback-item">
                  <p><strong>User:</strong> {{ fb.user.username }}</p>
                  <p><strong>Rating:</strong> {{ fb.rating }}</p>
                  <p><strong>Comment:</strong> {{ fb.comment }}</p>
                  <p><strong>Created At:</strong> {{ fb.created_at }}</p>
                  <hr />
                </div>
              </div>
              <div v-else>
                <p>No feedback available for this book.</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,
  data() {
    return {
      books: [],
      sections: [],
      searchQuery: '',
      currentBook: {
        book_id: null,
        book_name: '',
        section_id: null,
        authors: '',
        publish_year: '',
        status: 'available',
        description: '',
        cover_page: '',
        view_book: ''
      },
      currentSection: {
        section_id: null,
        section_name: '',
        section_description: ''
      },
      showBookModal: false,
      showSectionModal: false,
      showFeedbackModal: false,
      editingBook: false,
      editingSection: false,
      error: null,
      feedback: [],
      feedbackBookName: ''
    };
  },
  methods: {
    openBook(viewBook) {
      window.open(viewBook, '_blank');
    },
    getSectionName(sectionId) {
      const section = this.sections.find(sec => sec.section_id === sectionId);
      return section ? section.section_name : 'Unknown Section';
    },
    fetchBooks() {
      fetch('/api/books')
        .then(response => {
          if (!response.ok) {
            throw new Error(`Error ${response.status}: ${response.statusText}`);
          }
          return response.json();
        })
        .then(data => {
          this.books = data.books;
          console.log(this.books); // For debugging
        })
        .catch(error => {
          console.error('Error fetching books:', error);
          this.error = 'Failed to fetch books.';
        });
    },
    fetchSections() {
      fetch('/api/sections')
        .then(response => {
          if (!response.ok) {
            throw new Error(`Error ${response.status}: ${response.statusText}`);
          }
          return response.json();
        })
        .then(data => {
          this.sections = data.sections;
          console.log(this.sections); // For debugging
        })
        .catch(error => {
          console.error('Error fetching sections:', error);
          this.error = 'Failed to fetch sections.';
        });
    },
    searchBooks() {
      fetch(`/api/books?search=${this.searchQuery}`)
        .then(response => {
          if (!response.ok) {
            throw new Error(`Error ${response.status}: ${response.statusText}`);
          }
          return response.json();
        })
        .then(data => {
          this.books = data.books;
          console.log(this.books); // For debugging
        })
        .catch(error => {
          console.error('Error searching books:', error);
          this.error = 'Failed to search books.';
        });
    },
    saveBook() {
      const url = this.editingBook ? `/api/books/${this.currentBook.book_id}` : '/api/books';
      const method = this.editingBook ? 'PUT' : 'POST';

      fetch(url, {
        method: method,
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(this.currentBook)
      })
        .then(response => {
          if (!response.ok) {
            return response.text().then(text => {
              throw new Error(`Error ${response.status}: ${text}`);
            });
          }
          return response.json();
        })
        .then(data => {
          this.fetchBooks();
          this.closeBookModal();
        })
        .catch(error => {
          console.error('Error saving book:', error);
          this.error = 'Failed to save book.';
        });
    },
    saveSection() {
      const url = this.editingSection ? `/api/sections/${this.currentSection.section_id}` : '/api/sections';
      const method = this.editingSection ? 'PUT' : 'POST';

      fetch(url, {
        method: method,
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(this.currentSection)
      })
        .then(response => {
          if (!response.ok) {
            return response.text().then(text => {
              throw new Error(`Error ${response.status}: ${text}`);
            });
          }
          return response.json();
        })
        .then(data => {
          this.fetchSections();
          this.closeSectionModal();
        })
        .catch(error => {
          console.error('Error saving section:', error);
          this.error = 'Failed to save section.';
        });
    },
    deleteBook(bookId) {
      fetch(`/api/books/${bookId}`, {
        method: 'DELETE'
      })
        .then(response => {
          if (!response.ok) {
            throw new Error('Failed to delete book.');
          }
          this.fetchBooks();
        })
        .catch(error => {
          console.error('Error deleting book:', error);
          this.error = 'Failed to delete book.';
        });
    },
    deleteSection(sectionId) {
      fetch(`/api/sections/${sectionId}`, {
        method: 'DELETE'
      })
        .then(response => {
          if (!response.ok) {
            throw new Error('Failed to delete section.');
          }
          this.fetchSections();
        })
        .catch(error => {
          console.error('Error deleting section:', error);
          this.error = 'Failed to delete section.';
        });
    },
    viewFeedback(bookId) {
      fetch(`/api/books/${bookId}/feedback`)
        .then(response => {
          if (!response.ok) {
            throw new Error(`Error ${response.status}: ${response.statusText}`);
          }
          return response.json();
        })
        .then(data => {
          this.feedback = data.feedback;
          this.feedbackBookName = data.book_name;
          this.showFeedbackModal = true;
          console.log(this.feedback); // For debugging
        })
        .catch(error => {
          console.error('Error fetching feedback:', error);
          this.error = 'Failed to fetch feedback.';
        });
    },
    showAddBookModal() {
      this.editingBook = false;
      this.currentBook = {
        book_id: null,
        book_name: '',
        section_id: null,
        authors: '',
        publish_year: '',
        status: 'available',
        description: '',
        cover_page: '',
        view_book: ''
      };
      this.showBookModal = true;
    },
    showEditBookModal(book) {
      this.editingBook = true;
      this.currentBook = { ...book };
      this.showBookModal = true;
    },
    closeBookModal() {
      this.showBookModal = false;
    },
    showAddSectionModal() {
      this.editingSection = false;
      this.currentSection = {
        section_id: null,
        section_name: '',
        section_description: ''
      };
      this.showSectionModal = true;
    },
    showEditSectionModal(section) {
      this.editingSection = true;
      this.currentSection = { ...section };
      this.showSectionModal = true;
    },
    closeSectionModal() {
      this.showSectionModal = false;
    },
    closeFeedbackModal() {
      this.showFeedbackModal = false;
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
    },
    goToLibrarianDashboard() {
      this.$router.push('/librarian_dashboard');
    },
  },
  created() {
    this.fetchBooks();
    this.fetchSections();
  },

};

export default ManageBooks;
