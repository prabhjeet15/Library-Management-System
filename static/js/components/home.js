const Home = {
    template: `
      <div id="home" style="padding: 20px; text-align: center;">
        <h1 style="font-family: 'Arial', sans-serif; font-size: 36px; font-weight: bold; color: #333; text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.2); text-align: center; text-decoration: underline; padding: 10px 20px; border-radius: 5px;">Welcome to the Library</h1>
          
        <!-- Cards for different user roles -->
        <div class="card" style="width: 18rem; display: inline-block; margin: 20px; border: 2px solid #007bff; border-radius: 10px;">
          <div class="card-body">
            <router-link to="/login" class="btn btn-primary" style="width: 100%;">Librarian Login</router-link>
          </div>
        </div>
  
        <div class="card" style="width: 18rem; display: inline-block; margin: 20px; border: 2px solid #007bff; border-radius: 10px;">
          <div class="card-body">
            <router-link to="/login" class="btn btn-primary" style="width: 100%;">Student Login</router-link>
          </div>
        </div>
        <router-view></router-view>
        <custom-component></custom-component>
      </div>
    `,
    
    };
  
  export default Home;
  