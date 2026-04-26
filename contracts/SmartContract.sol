pragma solidity >= 0.8.11 <= 0.8.11;

contract SmartContract {
    string public user_registration;
    string public userdata;
       
    //call this function to register user details data to Blockchain
    function setSignup(string memory ur) public {
       user_registration = ur;	
    }
   //get register details
    function getSignup() public view returns (string memory) {
        return user_registration;
    }

    //call this function to manage file access details in Blockchain from cloud server
    function setData(string memory sd) public {
       userdata = sd;	
    }
   //get file details
    function getData() public view returns (string memory) {
        return userdata;
    }

    
   constructor() public {
        user_registration="";
	userdata="";
    }
}