import UsersList from "../components/UsersList";

export default function UsersPage() {
    return(
        <div className="page">
            <h2>Liste des utilisateurs</h2>
            <UsersList />
        </div>
    );
}